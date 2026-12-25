"""
Medikal Dental Görüntü İşleme ve Diş Çürük / Lezyon Tespit Motoru.

Uygulanan Algoritmik Boru Hattı (Pipeline):
1. Modalite Tespiti: HSV doygunluk (Saturation) dağılımıyla Röntgen (Bitewing/Panoramik) vs Ağız İçi Fotoğraf ayrımı.
2. Kenar Koruyucu Gürültü Bastırma: Bilateral Filtre ile mine-dentin sınırlarını bulanıklaştırmadan kuantum gürültü temizliği.
3. CLAHE (Contrast Limited Adaptive Histogram Equalization): 8x8 yerel karolarda kontrast güçlendirme.
4. Anatomik Mine/Kuron Maskeleme: Otsu + persentil eşikleme ve morfolojik kapama ile arka plan/ağız boşluğu eliminasyonu.
5. Morfolojik Black-Hat Radyolüsensi Çıkarımı & Lokal Yoğunluk Anomalisi: Sağlam mine ile çevrili mineral kaybı (çürük kavitasyon) odaklarının tespiti.
6. Bağlantılı Bileşen Analizi + IoU Non-Maximum Suppression (NMS) + FDI Diş Numaralandırma & ICDAS Derinlik Sınıflandırması.
"""

from __future__ import annotations

import base64
import time
import uuid
from typing import List, Optional, Tuple

import cv2
import numpy as np

from app.schemas.ai_clinical import (
    BoundingBoxNorm,
    CariesAnalysisResponse,
    DetectedDentalLesion,
    ImageQualityMetrics,
    SampleRadiographPreset,
)

UPPER_ARCH_FDI = [18, 17, 16, 15, 14, 13, 12, 11, 21, 22, 23, 24, 25, 26, 27, 28]
LOWER_ARCH_FDI = [48, 47, 46, 45, 44, 43, 42, 41, 31, 32, 33, 34, 35, 36, 37, 38]

SAMPLE_PRESETS: List[SampleRadiographPreset] = [
    SampleRadiographPreset(
        preset_id="bitewing_molar_caries",
        title="Bitewing Röntgen — Sağ Üst & Alt Azı Oklüzal/Arayüz Çürüğü",
        description="Sağ arka azı bölgesinde (#16 orta dentin çürüğü ve #46 başlangıç mine demineralizasyonu) sentetik kalibrasyon radyografisi.",
        modality="xray_radiograph",
        expected_focus_teeth=[16, 46],
    ),
    SampleRadiographPreset(
        preset_id="panoramic_deep_pulpitis",
        title="Panoramik Kesit — Derin Pulpa Yakınlığı (#36) ve Mevcut Restorasyon (#26)",
        description="Sol alt birinci büyük azıda (#36) derin dentin/pulpa komşuluğunda radyolüsent çürük lezyonu ve üst çenede radyoopak dolgu.",
        modality="xray_radiograph",
        expected_focus_teeth=[36, 26],
    ),
    SampleRadiographPreset(
        preset_id="multi_caries_screening",
        title="Çoklu Çürük Tarama Senaryosu — Çift Çene Demineralizasyon",
        description="Farklı derinlik seviyelerinde (E1/E2 mine ve D1/D2 dentin) çoklu çürük odaklarını içeren test röntgeni.",
        modality="xray_radiograph",
        expected_focus_teeth=[15, 24, 46],
    ),
]


def get_sample_radiograph_presets() -> List[SampleRadiographPreset]:
    return SAMPLE_PRESETS


def generate_sample_radiograph_bytes(preset_id: str = "bitewing_molar_caries") -> bytes:
    """
    Testler ve tek-tık canlı klinik demo için anatomik kuron/kök/pulpa katmanlarına
    ve gerçekçi radyolüsent çürük (demineralizasyon) odaklarına sahip dental X-Ray PNG üretir.
    """
    rng = np.random.default_rng(
        seed={
            "bitewing_molar_caries": 202601,
            "panoramic_deep_pulpitis": 202602,
            "multi_caries_screening": 202603,
        }.get(preset_id, 202601)
    )

    h, w = 420, 720
    canvas = np.full((h, w), 22, dtype=np.float32)

    # Yumuşak çene kemiği (trabeküler alveoler kemik) arka plan gradyanı
    yy, xx = np.mgrid[0:h, 0:w]
    arch_glow = 34.0 * np.exp(-((yy - h * 0.5) ** 2) / (2 * (h * 0.34) ** 2))
    canvas += arch_glow

    # Üst ve alt arkta 8'er diş kuronu çizimi
    cols = 8
    margin_x = 58
    usable_w = w - 2 * margin_x
    step_x = usable_w / cols

    tooth_centers_upper: List[Tuple[int, int]] = []
    tooth_centers_lower: List[Tuple[int, int]] = []

    for idx in range(cols):
        cx = int(margin_x + step_x * (idx + 0.5))
        crown_w = int(step_x * 0.41)

        # Üst diş (kök yukarıda, kuron ortanın üstünde)
        uy = int(h * 0.33 + 10 * np.sin(idx / (cols - 1) * np.pi))
        tooth_centers_upper.append((cx, uy))
        cv2.ellipse(canvas, (cx, uy - 48), (int(crown_w * 0.55), 42), 0, 0, 360, 118, -1)
        cv2.ellipse(canvas, (cx, uy), (crown_w, 36), 0, 0, 360, 198, -1)
        # Mine dış kabuğu daha parlak
        cv2.ellipse(canvas, (cx, uy + 6), (crown_w, 26), 0, 0, 180, 222, 6)

        # Alt diş (kuron ortanın altında, kök aşağıda)
        ly = int(h * 0.68 - 10 * np.sin(idx / (cols - 1) * np.pi))
        tooth_centers_lower.append((cx, ly))
        cv2.ellipse(canvas, (cx, ly + 48), (int(crown_w * 0.55), 42), 0, 0, 360, 116, -1)
        cv2.ellipse(canvas, (cx, ly), (crown_w, 36), 0, 0, 360, 196, -1)
        cv2.ellipse(canvas, (cx, ly - 6), (crown_w, 26), 0, 180, 360, 220, 6)

    # Senaryoya göre lokalize radyolüsent çürük kaviteleri (karanlık mineral kaybı odakları) ekle
    if preset_id == "panoramic_deep_pulpitis":
        # Sol alt azı (#36 -> sağ yarı indeks 5): geniş ve derin radyolüsent kavite
        cx, ly = tooth_centers_lower[5]
        cv2.circle(canvas, (cx - 4, ly - 10), 19, 54, -1)
        cv2.circle(canvas, (cx + 3, ly - 4), 13, 42, -1)
        # Sol üst azı (#26 -> indeks 5): parlak radyoopak metal/amalgam restorasyon (dolgu)
        ux, uy = tooth_centers_upper[5]
        cv2.ellipse(canvas, (ux, uy + 8), (18, 12), 0, 0, 360, 252, -1)
    elif preset_id == "multi_caries_screening":
        # 3 ayrı çürük odağı
        ux1, uy1 = tooth_centers_upper[2]
        cv2.circle(canvas, (ux1 + 10, uy1 + 8), 14, 68, -1)
        ux2, uy2 = tooth_centers_upper[4]
        cv2.circle(canvas, (ux2 - 8, uy2 + 10), 15, 60, -1)
        lx1, ly1 = tooth_centers_lower[1]
        cv2.circle(canvas, (lx1, ly1 - 12), 18, 48, -1)
    else:
        # Varsayılan: bitewing_molar_caries (#16 -> üst indeks 1 orta dentin çürüğü, #46 -> alt indeks 1 yüzeyel çürük)
        ux, uy = tooth_centers_upper[1]
        cv2.circle(canvas, (ux + 6, uy + 10), 16, 58, -1)
        lx, ly = tooth_centers_lower[1]
        cv2.circle(canvas, (lx - 8, ly - 11), 13, 76, -1)

    # Hafif Gauss bulanıklığı + gerçekçi röntgen kuantum gürültüsü
    canvas = cv2.GaussianBlur(canvas, (5, 5), 1.1)
    noise = rng.normal(0, 4.5, size=(h, w)).astype(np.float32)
    img_u8 = np.clip(canvas + noise, 0, 255).astype(np.uint8)
    bgr = cv2.cvtColor(img_u8, cv2.COLOR_GRAY2BGR)

    ok, encoded = cv2.imencode(".png", bgr)
    if not ok:
        raise RuntimeError("Örnek röntgen görüntüsü kodlanamadı.")
    return encoded.tobytes()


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


def _estimate_fdi_tooth_and_surface(
    norm_cx: float,
    norm_cy: float,
    norm_w: float,
    hint_tooth_number: Optional[int] = None,
) -> Tuple[int, str]:
    if hint_tooth_number and 11 <= hint_tooth_number <= 85:
        tooth = hint_tooth_number
    else:
        arch = UPPER_ARCH_FDI if norm_cy < 0.51 else LOWER_ARCH_FDI
        clamped_x = min(0.94, max(0.06, norm_cx))
        slot = int(((clamped_x - 0.06) / 0.88) * len(arch))
        slot = min(len(arch) - 1, max(0, slot))
        tooth = arch[slot]

    # Diş içi yatay ofsete göre tahminî yüzey
    local_phase = (norm_cx * 16.0) % 1.0
    if norm_w > 0.065 or 0.30 <= local_phase <= 0.70:
        surface = "occlusal"
    elif local_phase < 0.30:
        surface = "mesial" if (tooth // 10) in (2, 3) else "distal"
    else:
        surface = "distal" if (tooth // 10) in (2, 3) else "mesial"

    return tooth, surface


def analyze_dental_image(
    image_bytes: bytes,
    hint_tooth_number: Optional[int] = None,
    sensitivity: float = 0.5,
) -> CariesAnalysisResponse:
    """
    Yüklenen dental röntgen (X-Ray) veya ağız içi fotoğraf üzerinde
    CLAHE + Morfolojik Black-Hat Radyolüsensi + NMS çürük/restorasyon analizi çalıştırır.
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
        else "Ağız İçi Renkli Klinik Fotoğraf"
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

    # 3. Mine / Kuron Anatomik Zarflama Maskesi (arka plan karanlığını dışlamak için)
    otsu_thresh, _ = cv2.threshold(gray_clahe, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    adaptive_floor = max(65.0, float(otsu_thresh) * 0.88)
    crown_seed = (gray_clahe >= adaptive_floor).astype(np.uint8) * 255

    k_close_size = max(15, int(min(h, w) * 0.065) | 1)
    kernel_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_close_size, k_close_size))
    # Kuron içindeki karanlık çürük boşluklarını kapalı zarfın içine dahil et
    crown_envelope = cv2.morphologyEx(crown_seed, cv2.MORPH_CLOSE, kernel_close)
    kernel_erode = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    crown_interior = cv2.erode(crown_envelope, kernel_erode, iterations=1)

    # Görüntü kenar çerçevesindeki %4'lük artefakt kuşağını maskele
    pad_y, pad_x = max(4, int(h * 0.04)), max(4, int(w * 0.04))
    border_mask = np.zeros_like(crown_interior)
    border_mask[pad_y : h - pad_y, pad_x : w - pad_x] = 255
    crown_interior = cv2.bitwise_and(crown_interior, border_mask)

    enamel_coverage = round((float(np.count_nonzero(crown_envelope)) / img_area) * 100.0, 1)

    # 4. Morfolojik Black-Hat Radyolüsensi (Mineral Kaybı / Çürük) Haritası
    bh_size = max(21, int(min(h, w) * 0.085) | 1)
    kernel_bh = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (bh_size, bh_size))
    blackhat = cv2.morphologyEx(gray_clahe, cv2.MORPH_BLACKHAT, kernel_bh)

    if not is_xray:
        # Ağız içi renkli fotoğrafta kahverengi/siyah fissür pigmentasyon katkısı
        lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
        dark_chroma = cv2.subtract(255, lab[:, :, 0])
        blackhat = cv2.addWeighted(blackhat, 0.65, dark_chroma, 0.35, 0)

    anomaly_map = cv2.bitwise_and(blackhat, blackhat, mask=crown_interior)
    anomaly_smooth = cv2.GaussianBlur(anomaly_map, (7, 7), 1.4)

    # Duyarlılık ayarına göre dinamik eşikleme (sensitivity 0..1)
    clamped_sens = min(0.9, max(0.1, sensitivity))
    nonzero_vals = anomaly_smooth[crown_interior > 0]
    if nonzero_vals.size > 50:
        percentile_q = 95.5 - clamped_sens * 5.0  # sens=0.5 -> %93.0 persentil
        dyn_thresh = max(34.0, float(np.percentile(nonzero_vals, percentile_q)))
    else:
        dyn_thresh = 45.0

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
        if aspect > 4.2:
            continue  # Uzun ince diş arası çizgileri (interdental boşluk) ele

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

    # Radyoopak (çok parlak metal/kompozit) mevcut dolgu/restorasyon tespiti (sadece X-Ray'de)
    if is_xray and np.count_nonzero(crown_seed) > 100:
        p99 = float(np.percentile(gray_clahe[crown_seed > 0], 98.8))
        if p99 >= 244.0 and (p99 - crown_ref_intensity) >= 24.0:
            rest_mask = ((gray_clahe >= max(244, int(p99 - 3))) & (crown_interior > 0)).astype(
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
                            "px_box": (max(0, rx - 4), max(0, ry - 4), min(w - rx, rw_b + 8), min(h - ry, rh_b + 8)),
                            "cx": float(r_cent[r_lbl][0]) / w,
                            "cy": float(r_cent[r_lbl][1]) / h,
                            "area_ratio": r_area / img_area,
                            "drop_pct": 0.0,
                            "score": 0.89,
                            "kind": "filling",
                        }
                    )

    kept = _nms_candidates(raw_candidates, iou_threshold=0.28, max_detections=7)

    # 6. Görsel Çıktılar: CLAHE, Radyolüsensi Isı Haritası (Heatmap) ve Etiketli Görüntü
    clahe_bgr = cv2.cvtColor(gray_clahe, cv2.COLOR_GRAY2BGR)

    norm_anom = cv2.normalize(anomaly_smooth, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    color_heat = cv2.applyColorMap(norm_anom, cv2.COLORMAP_JET)
    # Yalnızca kuron zarfı içinde ısı haritasını bindir
    heatmap_bgr = clahe_bgr.copy()
    crown_bool = crown_envelope > 0
    blended = cv2.addWeighted(clahe_bgr, 0.55, color_heat, 0.45, 0)
    heatmap_bgr[crown_bool] = blended[crown_bool]

    annotated_bgr = (clahe_bgr if is_xray else bgr).copy()
    detections: List[DetectedDentalLesion] = []

    for idx, item in enumerate(kept, start=1):
        px_x, px_y, px_w, px_h = item["px_box"]
        norm_w = round(px_w / float(w), 4)
        norm_h = round(px_h / float(h), 4)
        tooth_num, surface = _estimate_fdi_tooth_and_surface(
            item["cx"], item["cy"], norm_w, hint_tooth_number if len(kept) == 1 else None
        )

        if item["kind"] == "filling":
            finding_type = "filling"
            finding_label_tr = "Mevcut Restorasyon / Dolgu"
            severity_code = "RESTORATION_PRESENT"
            severity_label_tr = "Radyoopak Restorasyon (Kontrol)"
            rec_proc = "Kenar Uyumu & Sekonder Çürük Kontrolü"
            note_sug = f"AI Radyoloji: Diş #{tooth_num} ({surface}) bölgesinde yüksek yoğunluklu mevcut restorasyon izlendi."
            box_color = (255, 191, 0)  # Kehribar / Mavi-Sarı (BGR)
        else:
            finding_type = "caries"
            drop = item["drop_pct"]
            area_r = item["area_ratio"]
            if drop >= 52.0 or area_r >= 0.0042:
                severity_code = "D2_D3_DEEP_PULPAL"
                severity_label_tr = "Derin Dentin Çürüğü / Pulpa Riski (D2-D3)"
                finding_label_tr = "Derin Diş Çürüğü"
                rec_proc = "Vitalite Testi + Kuafaj veya Kanal Tedavisi (Endodonti)"
                box_color = (60, 50, 245)  # Kırmızı (BGR)
            elif drop >= 33.0 or area_r >= 0.0018:
                severity_code = "D1_SUPERFICIAL_DENTIN"
                severity_label_tr = "Orta Dentin Çürüğü (D1)"
                finding_label_tr = "Dentin Çürüğü"
                rec_proc = "Kompozit Dolgu (Restoratif Tedavi)"
                box_color = (0, 145, 255)  # Turuncu (BGR)
            else:
                severity_code = "E1_E2_ENAMEL"
                severity_label_tr = "Başlangıç Mine Demineralizasyonu (E1-E2)"
                finding_label_tr = "Başlangıç Mine Çürüğü"
                rec_proc = "Florür Vernik / Fissür Örtücü veya Minimal İnvaziv Dolgu"
                box_color = (50, 215, 255)  # Sarı (BGR)

            note_sug = (
                f"AI Radyoloji Tespiti (%{int(item['score'] * 100)} güven): "
                f"Diş #{tooth_num} ({surface}) yüzeyinde {severity_label_tr} ile uyumlu "
                f"%{drop} radyolüsensi kaybı saptandı. Öneri: {rec_proc}."
            )

        cv2.rectangle(annotated_bgr, (px_x, px_y), (px_x + px_w, px_y + px_h), box_color, 2)
        tag = f"#{tooth_num} {int(item['score'] * 100)}%"
        (tw, th), _ = cv2.getTextSize(tag, cv2.FONT_HERSHEY_SIMPLEX, 0.46, 1)
        lbl_y1 = max(0, px_y - th - 8)
        cv2.rectangle(annotated_bgr, (px_x, lbl_y1), (px_x + tw + 8, lbl_y1 + th + 6), box_color, -1)
        cv2.putText(
            annotated_bgr,
            tag,
            (px_x + 4, lbl_y1 + th + 1),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.46,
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
            "CLAHE ve morfolojik radyolüsensi taramasında belirgin aktif çürük kavitasyonu "
            "izlenmedi. Klinik ayna-sond muayenesi ile korelasyon önerilir."
        )
    else:
        teeth_str = ", ".join(f"#{d.estimated_tooth_number}" for d in caries_list)
        summary_tr = (
            f"Görüntü üzerinde {len(caries_list)} adet olası çürük/demineralizasyon odağı "
            f"({teeth_str}) tespit edildi. En yüksek risk düzeyi: {risk_level}."
        )

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    return CariesAnalysisResponse(
        analysis_id=str(uuid.uuid4())[:12],
        pipeline_version="CLAHE-BlackHat-NMS-v2.0",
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
        ),
        lesion_count=len(detections),
        caries_count=len(caries_list),
        overall_risk_level=risk_level,  # type: ignore[arg-type]
        summary_tr=summary_tr,
        detections=detections,
        clahe_image_data_url=_encode_png_data_url(clahe_bgr),
        heatmap_image_data_url=_encode_png_data_url(heatmap_bgr),
        annotated_image_data_url=_encode_png_data_url(annotated_bgr),
    )
