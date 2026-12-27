"""
Medikal Dental Görüntü İşleme ve Diş Çürük / Lezyon Tespit Motoru (v2.5).

Uygulanan Çok Aşamalı Algoritmik Boru Hattı (Pipeline):
1. Modalite Tespiti: HSV doygunluk (Saturation) dağılımıyla Röntgen (Bitewing/Panoramik) vs Renkli Ağız İçi Fotoğraf ayrımı.
2. Kenar Koruyucu Gürültü Bastırma + CLAHE: Bilateral Filtre + 8x8 yerel karolarda kontrast güçlendirme.
3. Öklid Uzaklık Dönüşümü + İşaretçi Kontrollü Watershed Diş Kuronu Segmentasyonu:
   Üst ve alt diş arklarını ayırır, her diş kuronunu bağımsız poligon olarak segmente eder ve tahmini pulpa boynuzu merkezini çıkarır.
4. Çok Ölçekli 4-Yönlü Gabor Doku Filtre Bankası + Morfolojik Black-Hat + CIE-LAB Füzyonu:
   Fissür ve arayüz (interproksimal) mineral kaybı odaklarını pürüzsüz anatomik gölgelerden ayrıştırır.
5. Bağlantılı Bileşen Analizi + IoU Non-Maximum Suppression (NMS) + Segmente Kuron Üzerinden FDI Diş/Yüzey Eşleştirme.
6. Kantitatif Pulpa Yakınlık İndeksi (%) + ICDAS II (0..6) Klinik Evreleme + Ground-Truth mIoU / F1 Benchmark Değerlendiricisi.
"""

from __future__ import annotations

import base64
import time
import uuid
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from app.schemas.ai_clinical import (
    BenchmarkCaseMetric,
    BoundingBoxNorm,
    CariesAnalysisResponse,
    CariesBenchmarkReport,
    DetectedDentalLesion,
    ImageQualityMetrics,
    SampleRadiographPreset,
)

UPPER_ARCH_FDI = [18, 17, 16, 15, 14, 13, 12, 11, 21, 22, 23, 24, 25, 26, 27, 28]
LOWER_ARCH_FDI = [48, 47, 46, 45, 44, 43, 42, 41, 31, 32, 33, 34, 35, 36, 37, 38]

UPPER_POSTERIOR_8_FDI = [17, 16, 15, 14, 24, 25, 26, 27]
LOWER_POSTERIOR_8_FDI = [47, 46, 45, 44, 34, 35, 36, 37]

SAMPLE_PRESETS: List[SampleRadiographPreset] = [
    SampleRadiographPreset(
        preset_id="bitewing_molar_caries",
        title="Bitewing Röntgen — Sağ Üst & Alt Azı Oklüzal/Arayüz Çürüğü",
        description="Sağ arka azı bölgesinde (#16 orta dentin çürüğü ve #46 başlangıç mine demineralizasyonu) kalibrasyon radyografisi.",
        modality="xray_radiograph",
        expected_focus_teeth=[16, 46],
    ),
    SampleRadiographPreset(
        preset_id="panoramic_deep_pulpitis",
        title="Panoramik Kesit — Derin Pulpa Yakınlığı (#36) ve Mevcut Restorasyon (#26)",
        description="Sol alt birinci büyük azıda (#36) pulpa komşuluğunda derin radyolüsent çürük lezyonu ve üst çenede radyoopak dolgu.",
        modality="xray_radiograph",
        expected_focus_teeth=[36, 26],
    ),
    SampleRadiographPreset(
        preset_id="multi_caries_screening",
        title="Çoklu Çürük Tarama Senaryosu — Çift Çene Demineralizasyon",
        description="Farklı ICDAS II derinlik seviyelerinde (E1/E2 mine ve D1/D2 dentin) çoklu çürük odaklarını içeren test röntgeni.",
        modality="xray_radiograph",
        expected_focus_teeth=[15, 24, 46],
    ),
    SampleRadiographPreset(
        preset_id="intraoral_occlusal_caries",
        title="Renkli Ağız İçi Fotoğraf — Oklüzal Fissür Çürüğü (CIE-LAB + Gabor)",
        description="Ağız içi RGB kamera görüntüsünde oklüzal fissür pigmentasyonu ve kavitasyon tespiti.",
        modality="intraoral_photo",
        expected_focus_teeth=[16, 36],
    ),
]


def get_sample_radiograph_presets() -> List[SampleRadiographPreset]:
    return SAMPLE_PRESETS


def _generate_radiograph_with_ground_truth(
    preset_id: str = "bitewing_molar_caries",
    noise_sigma: float = 4.5,
) -> Tuple[bytes, List[Tuple[int, int, int, int]]]:
    """
    Hem örnek röntgen/ağız içi fotoğraf PNG baytlarını hem de piksel bazlı kesin
    Ground-Truth lezyon kutularını (x, y, w, h) üretir (mIoU & F1 Benchmark için).
    """
    rng = np.random.default_rng(
        seed={
            "bitewing_molar_caries": 202601,
            "panoramic_deep_pulpitis": 202602,
            "multi_caries_screening": 202603,
            "intraoral_occlusal_caries": 202604,
        }.get(preset_id, 202601)
        + int(noise_sigma * 10)
    )

    h, w = 420, 720
    cols = 8
    margin_x = 58
    usable_w = w - 2 * margin_x
    step_x = usable_w / cols
    gt_boxes: List[Tuple[int, int, int, int]] = []

    if preset_id == "intraoral_occlusal_caries":
        # Sıcak dişeti (pembe/kırmızımsı BGR) arka planı + fildişi renkli mine kuronları
        bgr = np.zeros((h, w, 3), dtype=np.float32)
        bgr[:, :] = (108.0, 112.0, 188.0)  # Dişeti tonu (BGR)

        tooth_centers_upper: List[Tuple[int, int]] = []
        tooth_centers_lower: List[Tuple[int, int]] = []

        for idx in range(cols):
            cx = int(margin_x + step_x * (idx + 0.5))
            crown_w = int(step_x * 0.40)
            uy = int(h * 0.33 + 8 * np.sin(idx / (cols - 1) * np.pi))
            ly = int(h * 0.68 - 8 * np.sin(idx / (cols - 1) * np.pi))
            tooth_centers_upper.append((cx, uy))
            tooth_centers_lower.append((cx, ly))

            # Mine fildişi rengi (BGR: 205, 228, 240)
            cv2.ellipse(bgr, (cx, uy), (crown_w, 36), 0, 0, 360, (198, 224, 238), -1)
            cv2.ellipse(bgr, (cx, uy + 5), (crown_w - 4, 24), 0, 0, 180, (214, 236, 246), 5)

            cv2.ellipse(bgr, (cx, ly), (crown_w, 36), 0, 0, 360, (196, 222, 236), -1)
            cv2.ellipse(bgr, (cx, ly - 5), (crown_w - 4, 24), 0, 180, 360, (212, 234, 245), 5)

        # Koyu kahverengi/siyah oklüzal fissür çürük kaviteleri
        ux, uy = tooth_centers_upper[1]
        cv2.circle(bgr, (ux + 2, uy + 6), 15, (32, 42, 74), -1)
        gt_boxes.append((ux + 2 - 17, uy + 6 - 17, 34, 34))

        lx, ly = tooth_centers_lower[5]
        cv2.circle(bgr, (lx - 3, ly - 7), 17, (24, 32, 58), -1)
        gt_boxes.append((lx - 3 - 19, ly - 7 - 19, 38, 38))

        bgr = cv2.GaussianBlur(bgr, (5, 5), 1.0)
        noise_rgb = rng.normal(0, noise_sigma, size=(h, w, 3)).astype(np.float32)
        img_u8 = np.clip(bgr + noise_rgb, 0, 255).astype(np.uint8)
        ok, encoded = cv2.imencode(".png", img_u8)
        if not ok:
            raise RuntimeError("Ağız içi örnek fotoğraf kodlanamadı.")
        return encoded.tobytes(), gt_boxes

    canvas = np.full((h, w), 22, dtype=np.float32)
    yy, _ = np.mgrid[0:h, 0:w]
    arch_glow = 34.0 * np.exp(-((yy - h * 0.5) ** 2) / (2 * (h * 0.34) ** 2))
    canvas += arch_glow

    tooth_centers_upper = []
    tooth_centers_lower = []

    for idx in range(cols):
        cx = int(margin_x + step_x * (idx + 0.5))
        crown_w = int(step_x * 0.41)

        uy = int(h * 0.33 + 10 * np.sin(idx / (cols - 1) * np.pi))
        tooth_centers_upper.append((cx, uy))
        cv2.ellipse(canvas, (cx, uy - 48), (int(crown_w * 0.55), 42), 0, 0, 360, 118, -1)
        cv2.ellipse(canvas, (cx, uy), (crown_w, 36), 0, 0, 360, 198, -1)
        cv2.ellipse(canvas, (cx, uy + 6), (crown_w, 26), 0, 0, 180, 222, 6)

        ly = int(h * 0.68 - 10 * np.sin(idx / (cols - 1) * np.pi))
        tooth_centers_lower.append((cx, ly))
        cv2.ellipse(canvas, (cx, ly + 48), (int(crown_w * 0.55), 42), 0, 0, 360, 116, -1)
        cv2.ellipse(canvas, (cx, ly), (crown_w, 36), 0, 0, 360, 196, -1)
        cv2.ellipse(canvas, (cx, ly - 6), (crown_w, 26), 0, 180, 360, 220, 6)

    if preset_id == "panoramic_deep_pulpitis":
        cx, ly = tooth_centers_lower[5]
        cv2.circle(canvas, (cx - 4, ly - 10), 19, 54, -1)
        cv2.circle(canvas, (cx + 3, ly - 4), 13, 42, -1)
        gt_boxes.append((cx - 24, ly - 30, 44, 42))

        ux, uy = tooth_centers_upper[5]
        cv2.ellipse(canvas, (ux, uy + 8), (18, 12), 0, 0, 360, 252, -1)
        gt_boxes.append((ux - 20, uy - 6, 40, 28))
    elif preset_id == "multi_caries_screening":
        ux1, uy1 = tooth_centers_upper[2]
        cv2.circle(canvas, (ux1 + 10, uy1 + 8), 14, 68, -1)
        gt_boxes.append((ux1 - 6, uy1 - 8, 32, 32))

        ux2, uy2 = tooth_centers_upper[4]
        cv2.circle(canvas, (ux2 - 8, uy2 + 10), 15, 60, -1)
        gt_boxes.append((ux2 - 25, uy2 - 7, 34, 34))

        lx1, ly1 = tooth_centers_lower[1]
        cv2.circle(canvas, (lx1, ly1 - 12), 18, 48, -1)
        gt_boxes.append((lx1 - 20, ly1 - 32, 40, 40))
    else:
        ux, uy = tooth_centers_upper[1]
        cv2.circle(canvas, (ux + 6, uy + 10), 16, 58, -1)
        gt_boxes.append((ux - 12, uy - 8, 36, 36))

        lx, ly = tooth_centers_lower[1]
        cv2.circle(canvas, (lx - 8, ly - 11), 13, 76, -1)
        gt_boxes.append((lx - 23, ly - 26, 30, 30))

    canvas = cv2.GaussianBlur(canvas, (5, 5), 1.1)
    noise = rng.normal(0, noise_sigma, size=(h, w)).astype(np.float32)
    img_u8 = np.clip(canvas + noise, 0, 255).astype(np.uint8)
    bgr = cv2.cvtColor(img_u8, cv2.COLOR_GRAY2BGR)

    ok, encoded = cv2.imencode(".png", bgr)
    if not ok:
        raise RuntimeError("Örnek röntgen görüntüsü kodlanamadı.")
    return encoded.tobytes(), gt_boxes


def generate_sample_radiograph_bytes(preset_id: str = "bitewing_molar_caries") -> bytes:
    raw_bytes, _ = _generate_radiograph_with_ground_truth(preset_id=preset_id, noise_sigma=4.5)
    return raw_bytes


def _encode_png_data_url(bgr_or_gray: np.ndarray) -> str:
    ok, buf = cv2.imencode(".png", bgr_or_gray)
    if not ok:
        raise ValueError("Görüntü PNG formatına dönüştürülemedi.")
    b64 = base64.b64encode(buf.tobytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _iou(box_a: Tuple[int, int, int, int], box_b: Tuple[int, int, int, int]) -> float:
    ax, ay, aw, ah = box_a
    bx, by, bw, bh = box_b
    x1 = max(ax, bx)
    y1 = max(ay, by)
    x2 = min(ax + aw, bx + bw)
    y2 = min(ay + ah, by + bh)
    inter_w = max(0, x2 - x1)
    inter_h = max(0, y2 - y1)
    inter = inter_w * inter_h
    if inter <= 0:
        return 0.0
    union = aw * ah + bw * bh - inter
    return inter / max(1, union)


def _nms_candidates(
    candidates: List[dict], iou_threshold: float = 0.30, max_detections: int = 8
) -> List[dict]:
    sorted_cands = sorted(candidates, key=lambda c: c["score"], reverse=True)
    kept: List[dict] = []
    for cand in sorted_cands:
        if any(_iou(cand["px_box"], k["px_box"]) > iou_threshold for k in kept):
            continue
        kept.append(cand)
        if len(kept) >= max_detections:
            break
    return kept


def _compute_multiscale_gabor_dark_response(gray_clahe: np.ndarray) -> np.ndarray:
    """
    4 yönlü (0, 45, 90, 135 derece) simetrik Gabor/DoG doku filtre bankasıyla
    oklüzal fissür ve kavitasyon odaklarını güçlendirir.
    """
    inv = (255 - gray_clahe).astype(np.float32)
    dog = cv2.GaussianBlur(inv, (5, 5), 1.0) - cv2.GaussianBlur(inv, (25, 25), 5.0)
    dog = np.maximum(0.0, dog)

    gabor_sum = np.zeros_like(inv)
    for theta in (0.0, np.pi / 4.0, np.pi / 2.0, 3.0 * np.pi / 4.0):
        kernel = cv2.getGaborKernel(
            ksize=(13, 13),
            sigma=2.8,
            theta=theta,
            lambd=9.0,
            gamma=0.75,
            psi=0,
            ktype=cv2.CV_32F,
        )
        kernel -= np.mean(kernel)
        resp = cv2.filter2D(inv, cv2.CV_32F, kernel)
        gabor_sum += np.maximum(0.0, resp) * 0.25

    blended = dog * 0.65 + gabor_sum * 0.35
    p99 = float(np.percentile(blended, 99.5)) if blended.size > 0 else 1.0
    if p99 > 1e-5:
        return np.clip((blended / p99) * 210.0, 0, 255).astype(np.uint8)
    return np.zeros_like(gray_clahe)


def _segment_tooth_crowns_watershed(
    gray_clahe: np.ndarray,
    crown_envelope: np.ndarray,
) -> Tuple[List[Dict], int]:
    """
    Öklid Uzaklık Dönüşümü (Distance Transform) + İşaretçi Kontrollü Watershed
    algoritması ile üst ve alt çenedeki diş kuronlarını bağımsız bölgelere ayırır
    ve her kuron için FDI diş numarası + tahmini pulpa odası merkezini hesaplar.
    """
    h, w = gray_clahe.shape[:2]
    row_profile = np.mean(crown_envelope[int(h * 0.35) : int(h * 0.65), :], axis=1)
    mid_split_y = int(h * 0.35) + int(np.argmin(row_profile)) if row_profile.size > 0 else h // 2

    # Dişler arası dikey kontak vadilerini belirginleştirmek için yatay erozyonlu çekirdek
    bright_floor = (
        float(np.percentile(gray_clahe[crown_envelope > 0], 42))
        if np.count_nonzero(crown_envelope) > 50
        else 140.0
    )
    enamel_core = ((gray_clahe >= bright_floor) & (crown_envelope > 0)).astype(np.uint8) * 255
    enamel_core = cv2.morphologyEx(
        enamel_core,
        cv2.MORPH_CLOSE,
        cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)),
    )

    crowns: List[Dict] = []

    for arch_name, y0, y1 in (("upper", 0, mid_split_y), ("lower", mid_split_y, h)):
        arch_mask = np.zeros_like(enamel_core)
        arch_mask[y0:y1, :] = enamel_core[y0:y1, :]
        if np.count_nonzero(arch_mask) < 120:
            continue

        dist = cv2.distanceTransform(arch_mask, cv2.DIST_L2, 5)
        max_d = float(np.max(dist))
        if max_d <= 2.0:
            continue

        # Yerel tepe noktalarından Watershed ön-plan tohumlarını üret
        dilated = cv2.dilate(dist, np.ones((19, 19), dtype=np.uint8))
        peaks = ((dist >= dilated - 1e-4) & (dist >= max_d * 0.36)).astype(np.uint8) * 255
        peaks = cv2.dilate(peaks, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))

        num_seeds, markers = cv2.connectedComponents(peaks)
        if num_seeds <= 1:
            continue

        sure_bg = cv2.dilate(arch_mask, np.ones((9, 9), dtype=np.uint8), iterations=1)
        unknown = cv2.subtract(sure_bg, peaks)
        markers = markers + 1
        markers[unknown == 255] = 0

        ws_input = cv2.cvtColor(gray_clahe, cv2.COLOR_GRAY2BGR)
        cv2.watershed(ws_input, markers)

        arch_crowns: List[Dict] = []
        min_crown_area = max(120, int(h * w * 0.002))

        for lbl in range(2, num_seeds + 1):
            region_mask = (markers == lbl) & (arch_mask > 0)
            area = int(np.count_nonzero(region_mask))
            if area < min_crown_area:
                continue

            ys, xs = np.where(region_mask)
            x_min, x_max = int(np.min(xs)), int(np.max(xs))
            y_min, y_max = int(np.min(ys)), int(np.max(ys))
            cx = float(np.mean(xs))
            cy = float(np.mean(ys))
            ch = max(12, y_max - y_min)

            # Pulpa boynuzu/odası kuron merkezinden köke doğru ~%22 içeridedir
            pulp_y = cy - ch * 0.20 if arch_name == "upper" else cy + ch * 0.20

            cnts, _ = cv2.findContours(
                region_mask.astype(np.uint8) * 255,
                cv2.RETR_EXTERNAL,
                cv2.CHAIN_APPROX_SIMPLE,
            )

            arch_crowns.append(
                {
                    "arch": arch_name,
                    "bbox": (x_min, y_min, x_max - x_min, y_max - y_min),
                    "cx": cx,
                    "cy": cy,
                    "pulp_center": (cx, pulp_y),
                    "contours": cnts,
                }
            )

        arch_crowns.sort(key=lambda c: c["cx"])
        count = len(arch_crowns)
        fdi_table = (
            (UPPER_POSTERIOR_8_FDI if count <= 8 else UPPER_ARCH_FDI)
            if arch_name == "upper"
            else (LOWER_POSTERIOR_8_FDI if count <= 8 else LOWER_ARCH_FDI)
        )

        for idx_c, crown_item in enumerate(arch_crowns):
            if count == len(fdi_table):
                fdi_num = fdi_table[idx_c]
            else:
                norm_x = min(0.94, max(0.06, crown_item["cx"] / float(w)))
                arch_full = UPPER_ARCH_FDI if arch_name == "upper" else LOWER_ARCH_FDI
                slot = min(len(arch_full) - 1, max(0, int(((norm_x - 0.06) / 0.88) * len(arch_full))))
                fdi_num = arch_full[slot]

            crown_item["fdi"] = fdi_num
            crowns.append(crown_item)

    return crowns, mid_split_y


def _match_lesion_to_segmented_crown(
    px_box: Tuple[int, int, int, int],
    norm_cx: float,
    norm_cy: float,
    norm_w: float,
    crowns: List[Dict],
    img_w: int,
    img_h: int,
    hint_tooth_number: Optional[int] = None,
) -> Tuple[int, str, float, Optional[Tuple[float, float]]]:
    """
    Tespit edilen lezyonu Watershed ile ayrıştırılmış en yakın diş kuronuna bağlar;
    gerçek kuron içi yatay konuma göre yüzey (mesial/occlusal/distal) ve pulpa odası
    yakınlık yüzdesini (0..100) hesaplar.
    """
    lx, ly, lw, lh = px_box
    lcx = lx + lw * 0.5
    lcy = ly + lh * 0.5

    matched_crown: Optional[Dict] = None
    best_dist = float("inf")
    for c in crowns:
        cx_Min, cy_Min, cw, ch = c["bbox"]
        in_y_band = (cy_Min - ch * 0.45) <= lcy <= (cy_Min + ch * 1.45)
        d = float(np.hypot(lcx - c["cx"], lcy - c["cy"]))
        if in_y_band and d < best_dist:
            best_dist = d
            matched_crown = c

    if matched_crown is not None and best_dist <= max(img_w, img_h) * 0.14:
        tooth = hint_tooth_number if (hint_tooth_number and 11 <= hint_tooth_number <= 85) else matched_crown["fdi"]
        cx_min, cy_min, cw, ch = matched_crown["bbox"]
        rel_x = (lcx - cx_min) / max(1.0, float(cw))

        if lw >= cw * 0.52 or 0.28 <= rel_x <= 0.72:
            surface = "occlusal"
        elif rel_x < 0.28:
            surface = "mesial" if (tooth // 10) in (2, 3) else "distal"
        else:
            surface = "distal" if (tooth // 10) in (2, 3) else "mesial"

        pulp_cx, pulp_cy = matched_crown["pulp_center"]
        # Lezyon kutusunun pulpa merkezine en yakın noktasının mesafesi
        nearest_x = min(max(pulp_cx, float(lx)), float(lx + lw))
        nearest_y = min(max(pulp_cy, float(ly)), float(ly + lh))
        dist_to_pulp = float(np.hypot(nearest_x - pulp_cx, nearest_y - pulp_cy))
        crown_radius = max(14.0, float(np.hypot(cw * 0.5, ch * 0.5)))
        pulp_prox = round(max(8.0, min(96.0, (1.0 - dist_to_pulp / crown_radius) * 100.0)), 1)
        return tooth, surface, pulp_prox, (pulp_cx, pulp_cy)

    # Yedek geometrik eşleştirme
    if hint_tooth_number and 11 <= hint_tooth_number <= 85:
        tooth = hint_tooth_number
    else:
        arch = UPPER_ARCH_FDI if norm_cy < 0.51 else LOWER_ARCH_FDI
        clamped_x = min(0.94, max(0.06, norm_cx))
        slot = min(len(arch) - 1, max(0, int(((clamped_x - 0.06) / 0.88) * len(arch))))
        tooth = arch[slot]

    local_phase = (norm_cx * 16.0) % 1.0
    if norm_w > 0.065 or 0.30 <= local_phase <= 0.70:
        surface = "occlusal"
    elif local_phase < 0.30:
        surface = "mesial" if (tooth // 10) in (2, 3) else "distal"
    else:
        surface = "distal" if (tooth // 10) in (2, 3) else "mesial"

    return tooth, surface, 35.0, None


def analyze_dental_image(
    image_bytes: bytes,
    hint_tooth_number: Optional[int] = None,
    sensitivity: float = 0.5,
) -> CariesAnalysisResponse:
    """
    Yüklenen dental röntgen (X-Ray) veya ağız içi fotoğraf üzerinde
    Bilateral + CLAHE + Watershed Kuron Segmentasyonu + Çok Ölçekli Gabor/Black-Hat/LAB + NMS
    çürük ve restorasyon analizi çalıştırır.
    """
    t0 = time.perf_counter()

    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    bgr_raw = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if bgr_raw is None or bgr_raw.size == 0:
        raise ValueError("Geçersiz veya bozuk görüntü dosyası. Lütfen PNG veya JPEG yükleyin.")

    orig_h, orig_w = bgr_raw.shape[:2]
    max_dim = 860
    scale = min(1.0, max_dim / float(max(orig_h, orig_w)))
    if scale < 1.0:
        bgr = cv2.resize(
            bgr_raw,
            (max(64, int(orig_w * scale)), max(64, int(orig_h * scale))),
            interpolation=cv2.INTER_AREA,
        )
    else:
        bgr = bgr_raw.copy()

    h, w = bgr.shape[:2]
    img_area = float(h * w)

    # 1. Modalite Tespiti (Röntgen vs Renkli Ağız İçi Fotoğraf)
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    mean_sat = float(np.mean(hsv[:, :, 1]))
    is_xray = mean_sat < 32.0
    modality = "xray_radiograph" if is_xray else "intraoral_photo"
    modality_label_tr = (
        "Dental Röntgen (Bitewing / Panoramik X-Ray)"
        if is_xray
        else "Ağız İçi Renkli Klinik Fotoğraf (RGB / CIE-LAB)"
    )

    gray_raw = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    raw_std = float(np.std(gray_raw))

    # 2. Bilateral Kenar-Koruyucu Denoising + CLAHE Kontrast İyileştirme
    denoised = cv2.bilateralFilter(gray_raw, d=7, sigmaColor=42, sigmaSpace=42)
    clahe = cv2.createCLAHE(clipLimit=2.6, tileGridSize=(8, 8))
    gray_clahe = clahe.apply(denoised)
    clahe_std = float(np.std(gray_clahe))
    contrast_gain = (
        round(((clahe_std - raw_std) / max(1.0, raw_std)) * 100.0, 1)
        if clahe_std >= raw_std
        else 0.0
    )

    # 3. Mine / Kuron Anatomik Zarflama Maskesi + Watershed Diş Segmentasyonu
    if is_xray:
        otsu_thresh, _ = cv2.threshold(gray_clahe, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        adaptive_floor = max(65.0, float(otsu_thresh) * 0.88)
        crown_seed = (gray_clahe >= adaptive_floor).astype(np.uint8) * 255
    else:
        # Renkli ağız içi fotoğrafta yüksek parlaklık & düşük kırmızı dişeti doygunluğu = mine dokusu
        crown_seed = ((hsv[:, :, 2] >= 165) & (hsv[:, :, 1] <= 88)).astype(np.uint8) * 255

    k_close_size = max(15, int(min(h, w) * 0.065) | 1)
    kernel_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_close_size, k_close_size))
    crown_envelope = cv2.morphologyEx(crown_seed, cv2.MORPH_CLOSE, kernel_close)

    enamel_coverage = round((float(np.count_nonzero(crown_envelope)) / img_area) * 100.0, 1)
    segmented_crowns, mid_split_y = _segment_tooth_crowns_watershed(gray_clahe, crown_envelope)

    # Watershed kuronlarının dışbükey zarflarından (convex hull) kuron-içi maske üret:
    # Böylece 45px+ geniş derin oklüzal kaviteler bile kuron içinde kalırken diş arası boşluklar %100 dışlanır.
    if len(segmented_crowns) >= 4:
        hull_mask = np.zeros_like(crown_seed)
        for c_seg in segmented_crowns:
            all_pts = np.vstack(c_seg["contours"])
            hull = cv2.convexHull(all_pts)
            cv2.fillConvexPoly(hull_mask, hull, 255)
        crown_interior = cv2.erode(
            hull_mask,
            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)),
            iterations=1,
        )
    else:
        crown_interior = cv2.erode(
            crown_envelope,
            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)),
            iterations=1,
        )

    pad_y, pad_x = max(4, int(h * 0.04)), max(4, int(w * 0.04))
    border_mask = np.zeros_like(crown_interior)
    border_mask[pad_y : h - pad_y, pad_x : w - pad_x] = 255
    crown_interior = cv2.bitwise_and(crown_interior, border_mask)

    # 4. Morfolojik Black-Hat + 4-Yönlü Gabor Doku Bankası (+ CIE-LAB Ağız İçi Füzyonu)
    bh_size = max(35, int(min(h, w) * 0.12) | 1)
    kernel_bh = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (bh_size, bh_size))
    blackhat = cv2.morphologyEx(gray_clahe, cv2.MORPH_BLACKHAT, kernel_bh)
    gabor_dark = _compute_multiscale_gabor_dark_response(gray_clahe)

    fused_response = cv2.addWeighted(blackhat, 0.76, gabor_dark, 0.24, 0)
    if not is_xray:
        lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
        dark_chroma = cv2.subtract(255, lab[:, :, 0])
        fused_response = cv2.addWeighted(fused_response, 0.62, dark_chroma, 0.38, 0)

    anomaly_map = cv2.bitwise_and(fused_response, fused_response, mask=crown_interior)
    anomaly_smooth = cv2.GaussianBlur(anomaly_map, (7, 7), 1.4)

    clamped_sens = min(0.9, max(0.1, sensitivity))
    nonzero_vals = anomaly_smooth[crown_interior > 0]
    if nonzero_vals.size > 50:
        percentile_q = 93.5 - clamped_sens * 6.0
        dyn_thresh = max(26.0, float(np.percentile(nonzero_vals, percentile_q)))
    else:
        dyn_thresh = 38.0

    lesion_mask = (anomaly_smooth >= dyn_thresh).astype(np.uint8) * 255
    lesion_mask = cv2.morphologyEx(
        lesion_mask,
        cv2.MORPH_OPEN,
        cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)),
    )

    # 5. Bağlantılı Bileşenler & Aday Çürük Kutuları
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(lesion_mask)
    min_box_area = max(36, int(img_area * 0.00025))
    max_box_area = int(img_area * 0.09)

    crown_ref_intensity = (
        float(np.percentile(gray_clahe[crown_seed > 0], 70))
        if np.count_nonzero(crown_seed) > 20
        else 185.0
    )

    raw_candidates: List[dict] = []
    for lbl in range(1, num_labels):
        x, y, bw_box, bh_box, area = (
            int(stats[lbl, cv2.CC_STAT_LEFT]),
            int(stats[lbl, cv2.CC_STAT_TOP]),
            int(stats[lbl, cv2.CC_STAT_WIDTH]),
            int(stats[lbl, cv2.CC_STAT_HEIGHT]),
            int(stats[lbl, cv2.CC_STAT_AREA]),
        )
        if area < min_box_area or area > max_box_area:
            continue

        aspect = max(bw_box, bh_box) / max(1.0, float(min(bw_box, bh_box)))
        if aspect > 3.6:
            continue

        # 1) Watershed kuron içi anatomik doğrulama: dişler arası dikey boşlukları (interdental gap) ele
        cx_px = float(centroids[lbl][0])
        cy_px = float(centroids[lbl][1])
        if len(segmented_crowns) >= 4:
            in_any_crown = False
            for c_seg in segmented_crowns:
                cx0, cy0, cw_s, ch_s = c_seg["bbox"]
                margin_side = cw_s * 0.05
                if (cx0 + margin_side) <= cx_px <= (cx0 + cw_s - margin_side) and (
                    cy0 - ch_s * 0.55
                ) <= cy_px <= (cy0 + ch_s * 1.55):
                    in_any_crown = True
                    break
            if not in_any_crown:
                continue

        # 2) Lezyon çevre halkasının (ring) en az %35 oranında mine/dentin dokusuna komşu olması
        rx0, ry0 = max(0, x - 6), max(0, y - 6)
        rx1, ry1 = min(w, x + bw_box + 6), min(h, y + bh_box + 6)
        sub_lbl = (labels[ry0:ry1, rx0:rx1] == lbl).astype(np.uint8)
        ring_mask = cv2.dilate(sub_lbl, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) - sub_lbl
        ring_seed = crown_seed[ry0:ry1, rx0:rx1]
        ring_pixels = int(np.count_nonzero(ring_mask))
        if ring_pixels > 0:
            enamel_surround_ratio = float(np.count_nonzero((ring_mask > 0) & (ring_seed > 0))) / ring_pixels
            if enamel_surround_ratio < 0.35:
                continue

        comp_mask = labels[y : y + bh_box, x : x + bw_box] == lbl
        roi_clahe = gray_clahe[y : y + bh_box, x : x + bw_box]
        roi_anom = anomaly_smooth[y : y + bh_box, x : x + bw_box]

        mean_lesion_gray = float(np.mean(roi_clahe[comp_mask]))
        peak_anomaly = float(np.max(roi_anom[comp_mask]))
        drop_pct = max(
            8.0,
            min(
                92.0,
                ((crown_ref_intensity - mean_lesion_gray) / max(1.0, crown_ref_intensity)) * 100.0,
            ),
        )

        if drop_pct < 16.0:
            continue

        conf = min(0.97, max(0.56, 0.48 + (peak_anomaly / 195.0) * 0.34 + (drop_pct / 100.0) * 0.22))
        pad = max(4, int(min(bw_box, bh_box) * 0.22))
        px_x = max(0, x - pad)
        px_y = max(0, y - pad)
        px_w = min(w - px_x, bw_box + 2 * pad)
        px_h = min(h - px_y, bh_box + 2 * pad)

        raw_candidates.append(
            {
                "px_box": (px_x, px_y, px_w, px_h),
                "cx": float(centroids[lbl][0]) / w,
                "cy": float(centroids[lbl][1]) / h,
                "area_ratio": area / img_area,
                "drop_pct": round(drop_pct, 1),
                "score": round(conf, 3),
                "kind": "caries",
            }
        )

    # Radyoopak mevcut dolgu/restorasyon tespiti (sadece X-Ray'de, ham yoğunluk üzerinden)
    if is_xray and np.count_nonzero(crown_seed) > 100:
        raw_crown_ref = float(np.percentile(gray_raw[crown_seed > 0], 75))
        p99_raw = float(np.percentile(gray_raw[crown_seed > 0], 99.0))
        if p99_raw >= 232.0 and (p99_raw - raw_crown_ref) >= 18.0:
            rest_mask = ((gray_raw >= max(230, int(p99_raw - 8))) & (crown_interior > 0)).astype(
                np.uint8
            ) * 255
            rest_mask = cv2.morphologyEx(
                rest_mask,
                cv2.MORPH_OPEN,
                cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)),
            )
            r_num, _, r_stats, r_cent = cv2.connectedComponentsWithStats(rest_mask)
            for r_lbl in range(1, r_num):
                rx, ry, rw_b, rh_b, r_area = (
                    int(r_stats[r_lbl, cv2.CC_STAT_LEFT]),
                    int(r_stats[r_lbl, cv2.CC_STAT_TOP]),
                    int(r_stats[r_lbl, cv2.CC_STAT_WIDTH]),
                    int(r_stats[r_lbl, cv2.CC_STAT_HEIGHT]),
                    int(r_stats[r_lbl, cv2.CC_STAT_AREA]),
                )
                if min_box_area <= r_area <= max_box_area * 0.6:
                    raw_candidates.append(
                        {
                            "px_box": (
                                max(0, rx - 4),
                                max(0, ry - 4),
                                min(w - rx, rw_b + 8),
                                min(h - ry, rh_b + 8),
                            ),
                            "cx": float(r_cent[r_lbl][0]) / w,
                            "cy": float(r_cent[r_lbl][1]) / h,
                            "area_ratio": r_area / img_area,
                            "drop_pct": 0.0,
                            "score": 0.89,
                            "kind": "filling",
                        }
                    )

    kept = _nms_candidates(raw_candidates, iou_threshold=0.28, max_detections=7)

    # 6. Görsel Katmanlar: CLAHE, Isı Haritası, Watershed Kuron Segmentasyonu ve AI Kutular
    clahe_bgr = cv2.cvtColor(gray_clahe, cv2.COLOR_GRAY2BGR)

    norm_anom = cv2.normalize(anomaly_smooth, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    color_heat = cv2.applyColorMap(norm_anom, cv2.COLORMAP_JET)
    heatmap_bgr = clahe_bgr.copy()
    crown_bool = crown_envelope > 0
    blended = cv2.addWeighted(clahe_bgr, 0.55, color_heat, 0.45, 0)
    heatmap_bgr[crown_bool] = blended[crown_bool]

    segmentation_bgr = (clahe_bgr if is_xray else bgr).copy()
    cv2.line(segmentation_bgr, (0, mid_split_y), (w, mid_split_y), (180, 120, 40), 1, cv2.LINE_AA)
    for c_obj in segmented_crowns:
        c_color = (210, 220, 45) if c_obj["arch"] == "upper" else (245, 175, 55)
        cv2.drawContours(segmentation_bgr, c_obj["contours"], -1, c_color, 1, cv2.LINE_AA)
        pcx, pcy = int(c_obj["pulp_center"][0]), int(c_obj["pulp_center"][1])
        cv2.circle(segmentation_bgr, (pcx, pcy), 4, (130, 90, 255), 1, cv2.LINE_AA)
        cv2.putText(
            segmentation_bgr,
            str(c_obj["fdi"]),
            (int(c_obj["cx"]) - 9, int(c_obj["cy"]) + 4),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.38,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

    annotated_bgr = (clahe_bgr if is_xray else bgr).copy()
    detections: List[DetectedDentalLesion] = []

    for idx, item in enumerate(kept, start=1):
        px_x, px_y, px_w, px_h = item["px_box"]
        norm_w = round(px_w / float(w), 4)
        norm_h = round(px_h / float(h), 4)
        tooth_num, surface, pulp_prox, pulp_pt = _match_lesion_to_segmented_crown(
            px_box=item["px_box"],
            norm_cx=item["cx"],
            norm_cy=item["cy"],
            norm_w=norm_w,
            crowns=segmented_crowns,
            img_w=w,
            img_h=h,
            hint_tooth_number=hint_tooth_number if len(kept) == 1 else None,
        )

        if item["kind"] == "filling":
            finding_type = "filling"
            finding_label_tr = "Mevcut Restorasyon / Dolgu"
            severity_code = "RESTORATION_PRESENT"
            severity_label_tr = "Radyoopak Restorasyon (Kontrol)"
            icdas_score = 0
            icdas_label_tr = "ICDAS 0 — Mevcut Restorasyon"
            pulp_prox = 0.0
            rec_proc = "Kenar Uyumu & Sekonder Çürük Kontrolü"
            note_sug = f"AI Radyoloji: Diş #{tooth_num} ({surface}) bölgesinde yüksek yoğunluklu mevcut restorasyon izlendi."
            box_color = (255, 191, 0)
        else:
            finding_type = "caries"
            drop = item["drop_pct"]
            area_r = item["area_ratio"]
            if drop >= 52.0 or area_r >= 0.0042 or pulp_prox >= 74.0:
                severity_code = "D2_D3_DEEP_PULPAL"
                severity_label_tr = "Derin Dentin Çürüğü / Pulpa Riski (D2-D3)"
                finding_label_tr = "Derin Diş Çürüğü"
                icdas_score = 6 if pulp_prox >= 74.0 or drop >= 62.0 else 5
                icdas_label_tr = f"ICDAS {icdas_score} — Derin Kavitasyon / Pulpa Riski"
                rec_proc = "Vitalite Testi + Kuafaj veya Kanal Tedavisi (Endodonti)"
                box_color = (60, 50, 245)
            elif drop >= 33.0 or area_r >= 0.0018 or pulp_prox >= 55.0:
                severity_code = "D1_SUPERFICIAL_DENTIN"
                severity_label_tr = "Orta Dentin Çürüğü (D1)"
                finding_label_tr = "Dentin Çürüğü"
                icdas_score = 4 if drop >= 40.0 else 3
                icdas_label_tr = f"ICDAS {icdas_score} — Orta Dentin Lezyonu"
                rec_proc = "Kompozit Dolgu (Restoratif Tedavi)"
                box_color = (0, 145, 255)
            else:
                severity_code = "E1_E2_ENAMEL"
                severity_label_tr = "Başlangıç Mine Demineralizasyonu (E1-E2)"
                finding_label_tr = "Başlangıç Mine Çürüğü"
                icdas_score = 2
                icdas_label_tr = "ICDAS 1-2 — Başlangıç Mine Demineralizasyonu"
                rec_proc = "Florür Vernik / Fissür Örtücü veya Minimal İnvaziv Dolgu"
                box_color = (50, 215, 255)

            note_sug = (
                f"AI Radyoloji (%{int(item['score'] * 100)} güven, {icdas_label_tr}): "
                f"Diş #{tooth_num} ({surface}) yüzeyinde %{drop} mineral kaybı ve "
                f"%{pulp_prox} pulpa yakınlığı saptandı. Öneri: {rec_proc}."
            )

            if pulp_pt is not None:
                lx_c = int(px_x + px_w * 0.5)
                ly_c = int(px_y + px_h * 0.5)
                cv2.line(
                    segmentation_bgr,
                    (lx_c, ly_c),
                    (int(pulp_pt[0]), int(pulp_pt[1])),
                    box_color,
                    2,
                    cv2.LINE_AA,
                )
                cv2.circle(segmentation_bgr, (lx_c, ly_c), 5, box_color, -1, cv2.LINE_AA)

        cv2.rectangle(annotated_bgr, (px_x, px_y), (px_x + px_w, px_y + px_h), box_color, 2)
        tag = f"#{tooth_num} ICDAS-{icdas_score} {int(item['score'] * 100)}%" if icdas_score > 0 else f"#{tooth_num} Dolgu"
        (tw, th), _ = cv2.getTextSize(tag, cv2.FONT_HERSHEY_SIMPLEX, 0.42, 1)
        lbl_y1 = max(0, px_y - th - 8)
        cv2.rectangle(annotated_bgr, (px_x, lbl_y1), (px_x + tw + 8, lbl_y1 + th + 6), box_color, -1)
        cv2.putText(
            annotated_bgr,
            tag,
            (px_x + 4, lbl_y1 + th + 1),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.42,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

        detections.append(
            DetectedDentalLesion(
                lesion_id=f"lesion-{idx}",
                estimated_tooth_number=tooth_num,
                finding_type=finding_type,
                finding_label_tr=finding_label_tr,
                severity_code=severity_code,
                severity_label_tr=severity_label_tr,
                estimated_surface=surface,  # type: ignore[arg-type]
                confidence=round(item["score"], 2),
                radiolucency_Drop_percent=item["drop_pct"],
                icdas_score=icdas_score,
                icdas_label_tr=icdas_label_tr,
                pulp_proximity_percent=pulp_prox,
                recommended_procedure=rec_proc,
                clinical_note_suggestion=note_sug,
                bbox=BoundingBoxNorm(
                    x=round(px_x / float(w), 4),
                    y=round(px_y / float(h), 4),
                    w=norm_w,
                    h=norm_h,
                ),
            )
        )

    caries_list = [d for d in detections if d.finding_type == "caries"]
    has_deep = any(d.severity_code == "D2_D3_DEEP_PULPAL" for d in caries_list)

    if has_deep or len(caries_list) >= 3:
        risk_level = "HIGH"
    elif len(caries_list) >= 1:
        risk_level = "MODERATE"
    else:
        risk_level = "LOW"

    if len(caries_list) == 0:
        summary_tr = (
            f"Watershed ({len(segmented_crowns)} diş kuronu) ve Gabor/CLAHE taramasında belirgin "
            "aktif çürük kavitasyonu izlenmedi. Klinik ayna-sond muayenesi önerilir."
        )
    else:
        teeth_str = ", ".join(
            f"#{d.estimated_tooth_number} (ICDAS-{d.icdas_score})" for d in caries_list
        )
        summary_tr = (
            f"Watershed ile {len(segmented_crowns)} diş kuronu segmente edildi; {len(caries_list)} adet "
            f"çürük/demineralizasyon odağı ({teeth_str}) saptandı. Risk düzeyi: {risk_level}."
        )

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    return CariesAnalysisResponse(
        analysis_id=str(uuid.uuid4())[:12],
        pipeline_version="Watershed-Gabor-CLAHE-BlackHat-NMS-v2.5",
        processing_time_ms=elapsed_ms,
        quality_metrics=ImageQualityMetrics(
            width=w,
            height=h,
            modality=modality,  # type: ignore[arg-type]
            modality_label_tr=modality_label_tr,
            raw_contrast_std=round(raw_std, 2),
            clahe_contrast_std=round(clahe_std, 2),
            contrast_gain_percent=contrast_gain,
            enamel_coverage_percent=enamel_coverage,
            segmented_crown_count=len(segmented_crowns),
        ),
        lesion_count=len(detections),
        caries_count=len(caries_list),
        overall_risk_level=risk_level,  # type: ignore[arg-type]
        summary_tr=summary_tr,
        detections=detections,
        clahe_image_data_url=_encode_png_data_url(clahe_bgr),
        heatmap_image_data_url=_encode_png_data_url(heatmap_bgr),
        segmentation_image_data_url=_encode_png_data_url(segmentation_bgr),
        annotated_image_data_url=_encode_png_data_url(annotated_bgr),
    )


def evaluate_caries_detector_benchmark(iou_threshold: float = 0.35) -> CariesBenchmarkReport:
    """
    4 farklı dental görüntüleme senaryosunu 2 farklı kuantum gürültü seviyesinde
    (toplam 8 kalibrasyon fantomu) Ground-Truth lezyon kutularına karşı koşturarak
    kesin Precision, Recall (Duyarlılık), F1-Skoru ve mIoU metriklerini hesaplar.
    """
    case_configs = [
        ("bitewing_molar_caries", 4.5, "Bitewing Azı Çürüğü (Standart Doz σ=4.5)"),
        ("bitewing_molar_caries", 9.0, "Bitewing Azı Çürüğü (Düşük Doz Gürültülü σ=9.0)"),
        ("panoramic_deep_pulpitis", 4.5, "Panoramik Derin Pulpa & Restorasyon (σ=4.5)"),
        ("panoramic_deep_pulpitis", 9.0, "Panoramik Derin Pulpa & Restorasyon (σ=9.0)"),
        ("multi_caries_screening", 4.5, "Çoklu Çift Çene Çürük Taraması (σ=4.5)"),
        ("multi_caries_screening", 9.0, "Çoklu Çift Çene Çürük Taraması (σ=9.0)"),
        ("intraoral_occlusal_caries", 4.5, "Renkli Ağız İçi Oklüzal Fissür (σ=4.5)"),
        ("intraoral_occlusal_caries", 9.0, "Renkli Ağız İçi Oklüzal Fissür (σ=9.0)"),
    ]

    total_gt = 0
    total_tp = 0
    total_fp = 0
    total_fn = 0
    matched_ious: List[float] = []
    latencies: List[float] = []
    case_metrics: List[BenchmarkCaseMetric] = []

    for preset_id, sigma, label in case_configs:
        png_bytes, gt_boxes = _generate_radiograph_with_ground_truth(
            preset_id=preset_id, noise_sigma=sigma
        )
        res = analyze_dental_image(png_bytes, sensitivity=0.55)
        w = res.quality_metrics.width
        h = res.quality_metrics.height
        latencies.append(res.processing_time_ms)

        pred_boxes = [
            (
                int(round(d.bbox.x * w)),
                int(round(d.bbox.y * h)),
                int(round(d.bbox.w * w)),
                int(round(d.bbox.h * h)),
            )
            for d in res.detections
        ]

        matched_gt = set()
        case_tp = 0
        case_ious: List[float] = []

        for p_box in pred_boxes:
            best_g = -1
            best_val = 0.0
            for g_idx, g_box in enumerate(gt_boxes):
                if g_idx in matched_gt:
                    continue
                val = _iou(p_box, g_box)
                if val > best_val:
                    best_val = val
                    best_g = g_idx

            if best_g != -1 and best_val >= iou_threshold:
                matched_gt.add(best_g)
                case_tp += 1
                case_ious.append(best_val)
                matched_ious.append(best_val)

        case_fp = max(0, len(pred_boxes) - case_tp)
        case_fn = max(0, len(gt_boxes) - case_tp)

        total_gt += len(gt_boxes)
        total_tp += case_tp
        total_fp += case_fp
        total_fn += case_fn

        case_mean_iou = (
            round((float(np.mean(case_ious)) * 100.0), 1) if case_ious else 0.0
        )

        case_metrics.append(
            BenchmarkCaseMetric(
                case_id=f"{preset_id}_s{int(sigma)}",
                title=label,
                modality=res.quality_metrics.modality,
                ground_truth_count=len(gt_boxes),
                detected_count=len(pred_boxes),
                true_positives=case_tp,
                false_positives=case_fp,
                false_negatives=case_fn,
                mean_iou_percent=case_mean_iou,
                processing_time_ms=res.processing_time_ms,
            )
        )

    precision = (total_tp / max(1, total_tp + total_fp)) * 100.0
    recall = (total_tp / max(1, total_tp + total_fn)) * 100.0
    f1 = (2.0 * precision * recall / max(1e-6, precision + recall)) if (precision + recall) > 0 else 0.0
    mean_iou = (float(np.mean(matched_ious)) * 100.0) if matched_ious else 0.0
    avg_lat = float(np.mean(latencies)) if latencies else 0.0

    return CariesBenchmarkReport(
        pipeline_version="Watershed-Gabor-CLAHE-BlackHat-NMS-v2.5",
        iou_match_threshold=iou_threshold,
        total_cases=len(case_configs),
        total_ground_truth_lesions=total_gt,
        true_positives=total_tp,
        false_positives=total_fp,
        false_negatives=total_fn,
        precision_percent=round(precision, 1),
        recall_percent=round(recall, 1),
        f1_score_percent=round(f1, 1),
        mean_iou_percent=round(mean_iou, 1),
        average_latency_ms=round(avg_lat, 2),
        cases=case_metrics,
    )
