import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  aiClinicalApi,
  CariesAnalysisResponse,
  CariesBenchmarkReport,
  DetectedDentalLesion,
  GenerateAiTreatmentPlanResponse,
} from '../../lib/api/aiClinicalApi';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Spinner } from '../../components/ui/Spinner';
import {
  Sparkles,
  Upload,
  CheckCircle2,
  Eye,
  Flame,
  ScanLine,
  AlertTriangle,
  PlusCircle,
  ClipboardList,
  Layers,
  BarChart3,
  History,
} from 'lucide-react';

interface AiRadiologyCariesPanelProps {
  patientId?: number;
  allowApplyToOdontogram?: boolean;
  onAnalysisComplete?: (analysis: CariesAnalysisResponse) => void;
}

type ViewLayer = 'annotated' | 'segmentation' | 'heatmap' | 'clahe' | 'raw';

export const AiRadiologyCariesPanel: React.FC<AiRadiologyCariesPanelProps> = ({
  patientId,
  allowApplyToOdontogram = true,
  onAnalysisComplete,
}) => {
  const queryClient = useQueryClient();
  const [sensitivity, setSensitivity] = useState<number>(0.55);
  const [activeLayer, setActiveLayer] = useState<ViewLayer>('annotated');
  const [rawPreviewUrl, setRawPreviewUrl] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<CariesAnalysisResponse | null>(null);
  const [appliedIds, setAppliedIds] = useState<Record<string, boolean>>({});
  const [editableTeeth, setEditableTeeth] = useState<Record<string, number>>({});
  const [generatedPlan, setGeneratedPlan] = useState<GenerateAiTreatmentPlanResponse | null>(null);
  const [benchmarkReport, setBenchmarkReport] = useState<CariesBenchmarkReport | null>(null);
  const [showBenchmark, setShowBenchmark] = useState<boolean>(false);
  const [showScanArchive, setShowScanArchive] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: scanArchive = [] } = useQuery({
    queryKey: ['ai-radiology-scans', patientId ?? 'self'],
    queryFn: () => aiClinicalApi.getRadiologyScanHistory(patientId),
    enabled: Boolean(patientId) || !allowApplyToOdontogram,
  });

  const benchmarkMutation = useMutation({
    mutationFn: () => aiClinicalApi.getRadiologyBenchmark(0.35),
    onSuccess: (rep) => {
      setBenchmarkReport(rep);
      setShowBenchmark(true);
    },
    onError: (err: any) => {
      setErrorMsg(err?.response?.data?.detail || 'Algoritma benchmark testi çalıştırılamadı.');
    },
  });

  const { data: presets = [] } = useQuery({
    queryKey: ['ai-radiology-presets'],
    queryFn: () => aiClinicalApi.getRadiologyPresets(),
  });

  const presetMutation = useMutation({
    mutationFn: (presetId: string) =>
      aiClinicalApi.analyzePresetRadiograph(presetId, sensitivity, patientId),
    onSuccess: (res) => {
      setErrorMsg(null);
      setRawPreviewUrl(res.raw_image_data_url);
      setAnalysis(res.analysis);
      setActiveLayer('annotated');
      setAppliedIds({});
      setGeneratedPlan(null);
      const map: Record<string, number> = {};
      res.analysis.detections.forEach((d) => {
        map[d.lesion_id] = d.estimated_tooth_number;
      });
      setEditableTeeth(map);
      queryClient.invalidateQueries({ queryKey: ['ai-radiology-scans', patientId ?? 'self'] });
      if (onAnalysisComplete) onAnalysisComplete(res.analysis);
    },
    onError: (err: any) => {
      setErrorMsg(err?.response?.data?.detail || 'Örnek röntgen analizi başarısız oldu.');
    },
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) =>
      aiClinicalApi.analyzeUploadedDentalImage(file, { sensitivity, patientId }),
    onSuccess: (res) => {
      setErrorMsg(null);
      setAnalysis(res);
      setActiveLayer('annotated');
      setAppliedIds({});
      setGeneratedPlan(null);
      const map: Record<string, number> = {};
      res.detections.forEach((d) => {
        map[d.lesion_id] = d.estimated_tooth_number;
      });
      setEditableTeeth(map);
      queryClient.invalidateQueries({ queryKey: ['ai-radiology-scans', patientId ?? 'self'] });
      if (onAnalysisComplete) onAnalysisComplete(res);
    },
    onError: (err: any) => {
      setErrorMsg(err?.response?.data?.detail || 'Görüntü analizi sırasında hata oluştu.');
    },
  });

  const applyFindingMutation = useMutation({
    mutationFn: async (lesion: DetectedDentalLesion) => {
      if (!patientId) throw new Error('Hasta ID bulunamadı.');
      const targetTooth = editableTeeth[lesion.lesion_id] || lesion.estimated_tooth_number;
      return aiClinicalApi.applyDetectionToOdontogram(patientId, {
        tooth_number: targetTooth,
        finding_type: lesion.finding_type,
        surface: lesion.estimated_surface,
        confidence: lesion.confidence,
        severity_label_tr: lesion.severity_label_tr,
        recommended_procedure: lesion.recommended_procedure,
        notes: lesion.clinical_note_suggestion,
      });
    },
    onSuccess: (_, lesion) => {
      setAppliedIds((prev) => ({ ...prev, [lesion.lesion_id]: true }));
      if (patientId) {
        queryClient.invalidateQueries({ queryKey: ['clinical-odontogram', patientId] });
        queryClient.invalidateQueries({ queryKey: ['clinical-history', patientId] });
      }
    },
    onError: (err: any) => {
      setErrorMsg(err?.response?.data?.detail || 'Bulgu Odontogram şemasına aktarılamadı.');
    },
  });

  const generatePlanMutation = useMutation({
    mutationFn: async () => {
      if (!patientId || !analysis) throw new Error('Analiz verisi bulunamadı.');
      const actionable = analysis.detections.filter((d) => d.finding_type !== 'filling');
      const sourceList = actionable.length > 0 ? actionable : analysis.detections;
      return aiClinicalApi.generateAiTreatmentPlan(patientId, {
        sync_odontogram_findings: true,
        detections: sourceList.map((d) => ({
          tooth_number: editableTeeth[d.lesion_id] || d.estimated_tooth_number,
          finding_type: d.finding_type,
          surface: d.estimated_surface,
          severity_code: d.severity_code,
          confidence: d.confidence,
          severity_label_tr: d.severity_label_tr,
          recommended_procedure: d.recommended_procedure,
          notes: d.clinical_note_suggestion,
        })),
      });
    },
    onSuccess: (planRes) => {
      setErrorMsg(null);
      setGeneratedPlan(planRes);
      if (patientId) {
        queryClient.invalidateQueries({ queryKey: ['clinical-odontogram', patientId] });
        queryClient.invalidateQueries({ queryKey: ['clinical-treatment-plans', patientId] });
        queryClient.invalidateQueries({ queryKey: ['clinical-history', patientId] });
      }
    },
    onError: (err: any) => {
      setErrorMsg(err?.response?.data?.detail || 'Otomatik tedavi planı oluşturulamadı.');
    },
  });

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const objectUrl = URL.createObjectURL(file);
    setRawPreviewUrl(objectUrl);
    uploadMutation.mutate(file);
  };

  const isAnalyzing = presetMutation.isPending || uploadMutation.isPending;

  const displayedImageSrc = (() => {
    if (!analysis) return rawPreviewUrl;
    switch (activeLayer) {
      case 'annotated':
        return analysis.annotated_image_data_url;
      case 'segmentation':
        return analysis.segmentation_image_data_url || analysis.annotated_image_data_url;
      case 'heatmap':
        return analysis.heatmap_image_data_url;
      case 'clahe':
        return analysis.clahe_image_data_url;
      case 'raw':
        return rawPreviewUrl || analysis.clahe_image_data_url;
    }
  })();

  return (
    <div className="bg-slate-950 text-slate-100 rounded-2xl p-5 border border-slate-800 space-y-5 shadow-lg">
      {/* Başlık & Algoritma Rozeti */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-sky-400" />
            <h3 className="text-base font-bold text-white">
              AI Dental Radyoloji & Çürük Tespit Motoru
            </h3>
            <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-sky-500/20 text-sky-300 border border-sky-400/30">
              Watershed + Gabor + CLAHE + NMS v2.5
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Watershed kuron segmentasyonu, 4-yönlü Gabor & Black-Hat radyolüsensi füzyonu, ICDAS II evrelemesi ve pulpa yakınlık analizi.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 self-start sm:self-auto">
          {scanArchive.length > 0 && (
            <button
              type="button"
              onClick={() => setShowScanArchive((prev) => !prev)}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-indigo-300 border border-indigo-500/30 text-xs font-bold transition-colors"
            >
              <History className="w-4 h-4" />
              <span>Tarama Arşivi ({scanArchive.length})</span>
            </button>
          )}
          <button
            type="button"
            onClick={() => {
              if (benchmarkReport) {
                setShowBenchmark((prev) => !prev);
              } else {
                benchmarkMutation.mutate();
              }
            }}
            disabled={benchmarkMutation.isPending}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-amber-300 border border-amber-500/30 text-xs font-bold transition-colors"
          >
            <BarChart3 className="w-4 h-4" />
            <span>
              {benchmarkMutation.isPending
                ? 'Hesaplanıyor...'
                : showBenchmark
                  ? 'Benchmark Gizle'
                  : 'mIoU / F1 Karnesi'}
            </span>
          </button>

          <label className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-500 text-white text-xs font-bold cursor-pointer transition-colors">
            <Upload className="w-4 h-4" />
            <span>Röntgen / Fotoğraf Yükle</span>
            <input
              type="file"
              accept="image/png,image/jpeg,image/webp"
              className="hidden"
              onChange={handleFileSelect}
              disabled={isAnalyzing}
            />
          </label>
        </div>
      </div>

      {showBenchmark && benchmarkReport && (
        <div className="p-4 rounded-xl bg-slate-900/95 border border-amber-500/35 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h4 className="text-xs font-bold text-amber-300">
                📊 Kantitatif Algoritma Doğrulama Karnesi ({benchmarkReport.total_cases} Fantom / {benchmarkReport.total_ground_truth_lesions} Ground-Truth Lezyon)
              </h4>
              <p className="text-[11px] text-slate-400">
                Boru Hattı: {benchmarkReport.pipeline_version} • IoU Eşleşme Eşiği ≥ {benchmarkReport.iou_match_threshold}
              </p>
            </div>
            <span className="text-xs font-mono text-slate-300">
              TP:{benchmarkReport.true_positives} • FP:{benchmarkReport.false_positives} • FN:{benchmarkReport.false_negatives}
            </span>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 text-center">
            <div className="bg-slate-950 p-2.5 rounded-lg border border-slate-800">
              <p className="text-[10px] text-slate-400">F1-Skoru</p>
              <p className="text-sm font-bold text-emerald-400">%{benchmarkReport.f1_score_percent}</p>
            </div>
            <div className="bg-slate-950 p-2.5 rounded-lg border border-slate-800">
              <p className="text-[10px] text-slate-400">Precision (Kesinlik)</p>
              <p className="text-sm font-bold text-sky-300">%{benchmarkReport.precision_percent}</p>
            </div>
            <div className="bg-slate-950 p-2.5 rounded-lg border border-slate-800">
              <p className="text-[10px] text-slate-400">Recall (Duyarlılık)</p>
              <p className="text-sm font-bold text-indigo-300">%{benchmarkReport.recall_percent}</p>
            </div>
            <div className="bg-slate-950 p-2.5 rounded-lg border border-slate-800">
              <p className="text-[10px] text-slate-400">Ortalama IoU (mIoU)</p>
              <p className="text-sm font-bold text-amber-300">%{benchmarkReport.mean_iou_percent}</p>
            </div>
            <div className="bg-slate-950 p-2.5 rounded-lg border border-slate-800 col-span-2 sm:col-span-1">
              <p className="text-[10px] text-slate-400">Ort. Gecikme</p>
              <p className="text-sm font-bold text-white">{benchmarkReport.average_latency_ms} ms</p>
            </div>
          </div>
        </div>
      )}

      {showScanArchive && scanArchive.length > 0 && (
        <div className="p-4 rounded-xl bg-slate-900/95 border border-indigo-500/35 space-y-2.5">
          <h4 className="text-xs font-bold text-indigo-300 flex items-center gap-1.5">
            <History className="w-4 h-4" />
            <span>Kayıtlı AI Radyoloji Tarama Arşivi & Boylamsal İlerleme ({scanArchive.length})</span>
          </h4>
          <div className="space-y-2 max-h-[210px] overflow-y-auto pr-1">
            {scanArchive.map((item) => (
              <div
                key={item.id}
                className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs"
              >
                <div className="space-y-0.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-bold text-white">{item.source_label}</span>
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-sky-300">
                      {item.caries_count} Çürük • Maks ICDAS-{item.max_icdas_score}
                    </span>
                    {item.detected_teeth.length > 0 && (
                      <span className="text-[10px] text-slate-400">
                        Dişler: {item.detected_teeth.map((t) => `#${t}`).join(', ')}
                      </span>
                    )}
                  </div>
                  {item.progression_note_tr && (
                    <p className="text-[11px] text-indigo-300">{item.progression_note_tr}</p>
                  )}
                </div>
                <span className="text-[10px] text-slate-400 shrink-0">
                  {item.created_at ? new Date(item.created_at).toLocaleString('tr-TR') : ''}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Duyarlılık ve Hazır Kalibrasyon Röntgenleri */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 bg-slate-900/90 p-3.5 rounded-xl border border-slate-800">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold text-slate-400 mr-1">
            Örnek Kalibrasyon Röntgeni:
          </span>
          {(presets.length > 0
            ? presets
            : [
                {
                  preset_id: 'bitewing_molar_caries',
                  title: 'Bitewing Azı Çürüğü (#16, #46)',
                },
                {
                  preset_id: 'panoramic_deep_pulpitis',
                  title: 'Derin Pulpa Riski (#36) & Dolgu',
                },
                {
                  preset_id: 'multi_caries_screening',
                  title: 'Çoklu Çürük Taraması',
                },
              ]
          ).map((preset) => (
            <button
              key={preset.preset_id}
              type="button"
              onClick={() => presetMutation.mutate(preset.preset_id)}
              disabled={isAnalyzing}
              className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-sky-300 border border-slate-700 transition-colors disabled:opacity-50"
            >
              🦷 {preset.title.split('—')[0].trim()}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <span className="text-xs text-slate-400">Duyarlılık:</span>
          <input
            type="range"
            min={0.2}
            max={0.85}
            step={0.05}
            value={sensitivity}
            onChange={(e) => setSensitivity(parseFloat(e.target.value))}
            className="w-24 accent-sky-500"
          />
          <span className="text-xs font-mono text-sky-300 w-9">
            %{Math.round(sensitivity * 100)}
          </span>
        </div>
      </div>

      {errorMsg && (
        <div className="p-3 rounded-xl bg-rose-950/60 border border-rose-700/60 text-rose-200 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {isAnalyzing && (
        <div className="py-10 flex flex-col items-center justify-center gap-3 text-slate-300">
          <Spinner className="w-7 h-7 text-sky-400" />
          <span className="text-xs font-medium">
            Bilateral gürültü bastırma, CLAHE kontrast iyileştirme ve morfolojik radyolüsensi analizi çalıştırılıyor...
          </span>
        </div>
      )}

      {/* Analiz Sonucu & Katmanlı Görüntüleyici */}
      {!isAnalyzing && analysis && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          {/* Sol: Çok Katmanlı Radyoloji Görüntüleyici */}
          <div className="lg:col-span-7 space-y-3">
            <div className="flex flex-wrap items-center gap-1.5 bg-slate-900 p-1.5 rounded-xl border border-slate-800">
              <button
                type="button"
                onClick={() => setActiveLayer('annotated')}
                className={`flex-1 py-1.5 px-2.5 rounded-lg text-xs font-semibold flex items-center justify-center gap-1.5 transition-colors ${
                  activeLayer === 'annotated'
                    ? 'bg-sky-600 text-white'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                <ScanLine className="w-3.5 h-3.5" /> AI Kutular ({analysis.lesion_count})
              </button>
              {analysis.segmentation_image_data_url && (
                <button
                  type="button"
                  onClick={() => setActiveLayer('segmentation')}
                  className={`flex-1 py-1.5 px-2.5 rounded-lg text-xs font-semibold flex items-center justify-center gap-1.5 transition-colors ${
                    activeLayer === 'segmentation'
                      ? 'bg-indigo-600 text-white'
                      : 'text-slate-400 hover:text-white'
                  }`}
                >
                  <Layers className="w-3.5 h-3.5" /> Kuron & Pulpa
                </button>
              )}
              <button
                type="button"
                onClick={() => setActiveLayer('heatmap')}
                className={`flex-1 py-1.5 px-2.5 rounded-lg text-xs font-semibold flex items-center justify-center gap-1.5 transition-colors ${
                  activeLayer === 'heatmap'
                    ? 'bg-amber-600 text-white'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                <Flame className="w-3.5 h-3.5" /> Radyolüsensi Isı Haritası
              </button>
              <button
                type="button"
                onClick={() => setActiveLayer('clahe')}
                className={`flex-1 py-1.5 px-2.5 rounded-lg text-xs font-semibold flex items-center justify-center gap-1.5 transition-colors ${
                  activeLayer === 'clahe'
                    ? 'bg-emerald-600 text-white'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                <Eye className="w-3.5 h-3.5" /> CLAHE Filtreli
              </button>
              {rawPreviewUrl && (
                <button
                  type="button"
                  onClick={() => setActiveLayer('raw')}
                  className={`py-1.5 px-2.5 rounded-lg text-xs font-semibold transition-colors ${
                    activeLayer === 'raw'
                      ? 'bg-slate-700 text-white'
                      : 'text-slate-400 hover:text-white'
                  }`}
                >
                  Ham
                </button>
              )}
            </div>

            <div className="relative rounded-xl overflow-hidden bg-black border border-slate-800 flex items-center justify-center min-h-[250px]">
              {displayedImageSrc && (
                <img
                  src={displayedImageSrc}
                  alt="AI Dental Radyoloji Analizi"
                  className="max-h-[340px] w-auto object-contain"
                />
              )}
            </div>

            {/* Görüntü İşleme Kalite Metrikleri */}
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 text-center">
              <div className="bg-slate-900 p-2.5 rounded-xl border border-slate-800">
                <p className="text-[10px] text-slate-400">Modalite</p>
                <p className="text-xs font-bold text-white truncate">
                  {analysis.quality_metrics.modality === 'xray_radiograph' ? 'X-Ray Röntgen' : 'Ağız İçi RGB'}
                </p>
              </div>
              <div className="bg-slate-900 p-2.5 rounded-xl border border-slate-800">
                <p className="text-[10px] text-slate-400">Watershed Kuron</p>
                <p className="text-xs font-bold text-indigo-300">
                  {analysis.quality_metrics.segmented_crown_count ?? 0} Diş
                </p>
              </div>
              <div className="bg-slate-900 p-2.5 rounded-xl border border-slate-800">
                <p className="text-[10px] text-slate-400">CLAHE Artışı</p>
                <p className="text-xs font-bold text-emerald-400">
                  +%{analysis.quality_metrics.contrast_gain_percent}
                </p>
              </div>
              <div className="bg-slate-900 p-2.5 rounded-xl border border-slate-800">
                <p className="text-[10px] text-slate-400">Mine Kapsamı</p>
                <p className="text-xs font-bold text-sky-300">
                  %{analysis.quality_metrics.enamel_coverage_percent}
                </p>
              </div>
              <div className="bg-slate-900 p-2.5 rounded-xl border border-slate-800 col-span-2 sm:col-span-1">
                <p className="text-[10px] text-slate-400">İşlem Süresi</p>
                <p className="text-xs font-bold text-amber-300">
                  {analysis.processing_time_ms} ms
                </p>
              </div>
            </div>
          </div>

          {/* Sağ: Tespit Edilen Çürük/Restorasyon Bulguları & Odontogram Aktarımı */}
          <div className="lg:col-span-5 space-y-3">
            <div className="p-3.5 rounded-xl bg-slate-900 border border-slate-800 space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-slate-300">Klinik Risk Özeti</span>
                <Badge
                  variant={
                    analysis.overall_risk_level === 'HIGH'
                      ? 'danger'
                      : analysis.overall_risk_level === 'MODERATE'
                        ? 'warning'
                        : 'success'
                  }
                >
                  {analysis.overall_risk_level === 'HIGH'
                    ? 'YÜKSEK RİSK'
                    : analysis.overall_risk_level === 'MODERATE'
                      ? 'ORTA RİSK'
                      : 'DÜŞÜK RİSK'}
                </Badge>
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">{analysis.summary_tr}</p>

              {allowApplyToOdontogram && patientId && analysis.detections.length > 0 && (
                <div className="pt-2">
                  <Button
                    size="sm"
                    onClick={() => generatePlanMutation.mutate()}
                    disabled={generatePlanMutation.isPending || !!generatedPlan}
                    className="w-full bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold gap-1.5 justify-center"
                  >
                    <ClipboardList className="w-4 h-4" />
                    <span>
                      {generatedPlan
                        ? `✓ Tedavi Planı Oluşturuldu (#${generatedPlan.treatment_plan_id})`
                        : generatePlanMutation.isPending
                          ? 'Öncelik Sıralı Plan Sentezleniyor...'
                          : '⚡ Bulgulardan Sıralı Tedavi Planı Oluştur'}
                    </span>
                  </Button>
                </div>
              )}
            </div>

            {generatedPlan && (
              <div className="p-3.5 rounded-xl bg-indigo-950/50 border border-indigo-500/50 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-indigo-200">
                    {generatedPlan.plan_title}
                  </span>
                  <span className="text-xs font-mono font-bold text-emerald-400">
                    ₺{generatedPlan.total_estimated_cost.toLocaleString('tr-TR')}
                  </span>
                </div>
                <div className="space-y-1">
                  {generatedPlan.steps.map((st) => (
                    <div
                      key={`step-${st.sequence_order}`}
                      className="text-[11px] text-slate-200 flex items-center justify-between bg-slate-900/70 px-2.5 py-1.5 rounded-lg"
                    >
                      <span className="truncate mr-2">
                        <strong>{st.sequence_order}.</strong> Diş #{st.tooth_number} — {st.procedure_name}
                      </span>
                      <span className="text-indigo-300 font-mono shrink-0">
                        ₺{st.estimated_cost.toLocaleString('tr-TR')}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="space-y-2.5 max-h-[340px] overflow-y-auto pr-1">
              {analysis.detections.length === 0 ? (
                <div className="p-5 rounded-xl bg-slate-900/60 border border-slate-800 text-center text-xs text-slate-400">
                  Eşik değerin üzerinde çürük lezyonu saptanmadı. Duyarlılık çubuğunu artırarak tekrar tarayabilirsiniz.
                </div>
              ) : (
                analysis.detections.map((det) => {
                  const isApplied = !!appliedIds[det.lesion_id];
                  const toothVal = editableTeeth[det.lesion_id] ?? det.estimated_tooth_number;
                  const isDeep = det.severity_code === 'D2_D3_DEEP_PULPAL';

                  return (
                    <div
                      key={det.lesion_id}
                      className={`p-3.5 rounded-xl border space-y-2 ${
                        isDeep
                          ? 'bg-rose-950/30 border-rose-700/60'
                          : det.finding_type === 'caries'
                            ? 'bg-amber-950/25 border-amber-700/50'
                            : 'bg-sky-950/25 border-sky-700/50'
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <span className="text-xs font-bold text-white">
                            {det.finding_label_tr} ({det.estimated_surface.toUpperCase()})
                          </span>
                          <p className="text-[11px] text-slate-300">
                            {det.icdas_label_tr || det.severity_label_tr}
                          </p>
                        </div>
                        <span className="text-xs font-mono font-bold px-2 py-0.5 rounded-md bg-slate-800 text-emerald-400">
                          %{Math.round(det.confidence * 100)} Güven
                        </span>
                      </div>

                      {det.finding_type === 'caries' && typeof det.pulp_proximity_percent === 'number' && (
                        <div className="space-y-1">
                          <div className="flex items-center justify-between text-[10px]">
                            <span className="text-slate-400">Pulpa Odası Yakınlığı:</span>
                            <span
                              className={`font-bold ${
                                det.pulp_proximity_percent >= 70
                                  ? 'text-rose-400'
                                  : 'text-amber-300'
                              }`}
                            >
                              %{det.pulp_proximity_percent} (Mineral Kaybı: %{det.radiolucency_Drop_percent})
                            </span>
                          </div>
                          <div className="h-1.5 w-full bg-slate-900 rounded-full overflow-hidden">
                            <div
                              className={`h-1.5 rounded-full ${
                                det.pulp_proximity_percent >= 70
                                  ? 'bg-rose-500'
                                  : 'bg-amber-400'
                              }`}
                              style={{ width: `${Math.min(100, det.pulp_proximity_percent)}%` }}
                            />
                          </div>
                        </div>
                      )}

                      <p className="text-[11px] text-sky-300 font-medium">
                        Önerilen Müdahale: {det.recommended_procedure}
                      </p>

                      {allowApplyToOdontogram && patientId && (
                        <div className="pt-2 border-t border-slate-800 flex items-center justify-between gap-2">
                          <div className="flex items-center gap-1.5">
                            <span className="text-[11px] text-slate-400">FDI Diş #:</span>
                            <input
                              type="number"
                              min={11}
                              max={85}
                              value={toothVal}
                              onChange={(e) =>
                                setEditableTeeth((prev) => ({
                                  ...prev,
                                  [det.lesion_id]: Number(e.target.value),
                                }))
                              }
                              className="w-14 px-2 py-1 text-xs font-bold rounded-md bg-slate-900 border border-slate-700 text-white"
                            />
                          </div>

                          {isApplied ? (
                            <span className="inline-flex items-center gap-1 text-xs font-bold text-emerald-400">
                              <CheckCircle2 className="w-4 h-4" /> Odontogram'a İşlendi
                            </span>
                          ) : (
                            <Button
                              size="sm"
                              onClick={() => applyFindingMutation.mutate(det)}
                              disabled={applyFindingMutation.isPending}
                              className="bg-emerald-600 hover:bg-emerald-500 text-white text-xs py-1 px-2.5 gap-1"
                            >
                              <PlusCircle className="w-3.5 h-3.5" />
                              <span>Odontogram'a İşle</span>
                            </Button>
                          )}
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
