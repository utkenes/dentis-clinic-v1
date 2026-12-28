import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation, useQuery } from '@tanstack/react-query';
import {
  aiClinicalApi,
  CariesAnalysisResponse,
  ClinicalAssistantResponse,
} from '../../lib/api/aiClinicalApi';
import { AiRadiologyCariesPanel } from '../../features/clinical-ai/AiRadiologyCariesPanel';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { Spinner } from '../../components/ui/Spinner';
import {
  Bot,
  Stethoscope,
  ShieldAlert,
  CheckCircle2,
  Send,
  CalendarPlus,
  Pill,
  Activity,
  Sparkles,
} from 'lucide-react';

interface ChatTurn {
  id: string;
  sender: 'user' | 'assistant';
  text: string;
  mode: 'PRE_VISIT' | 'POST_VISIT';
  responseMeta?: ClinicalAssistantResponse;
}

const PRE_VISIT_QUICK_SYMPTOMS = [
  { key: 'cold_sweet_sensitivity', label: 'Soğuk / tatlı hassasiyeti', prompt: 'Sol arka dişimde soğuk su içerken ve tatlı yerken sızlama oluyor.' },
  { key: 'spontaneous_night_pain', label: 'Gece uyandıran zonklama', prompt: 'Gece uykudan uyandıran şiddetli zonklayıcı diş ağrım var.' },
  { key: 'broken_filling_tooth', label: 'Kırık diş / düşen dolgu', prompt: 'Eski dolgum düştü ve çiğnerken dişimde batma hissediyorum.' },
  { key: 'facial_swelling_fever', label: 'Yüzde şişlik / ateş', prompt: 'Yanağımda belirgin şişlik, zonklama ve hafif ateş başladı.' },
  { key: 'bleeding_gums', label: 'Diş eti kanaması', prompt: 'Dişlerimi fırçalarken diş etlerimde sürekli kanama oluyor.' },
];

const POST_VISIT_QUICK_PROMPTS = [
  { label: 'İşlem sonrası normal mi?', prompt: 'Son yapılan işlemimden sonra hafif sızlama ve çiğneme hassasiyeti var, normal midir?' },
  { label: 'Dolgu yüksekliği hissi', prompt: 'Yapılan dolgudan sonra ağzımı kapatınca yükseklik ve erken temas hissediyorum.' },
  { label: 'Çekim sonrası kanama', prompt: 'Diş çekimi sonrası sızıntı şeklinde kanama devam ediyor, ne yapmalıyım?' },
  { label: 'İlaç ve beslenme sorusu', prompt: 'Reçetemdeki ilaçları nasıl kullanmalıyım ve bugün ne zaman yemek yiyebilirim?' },
];

export const PatientAiAssistantPage: React.FC = () => {
  const navigate = useNavigate();
  const [mode, setMode] = useState<'PRE_VISIT' | 'POST_VISIT'>('PRE_VISIT');
  const [inputText, setInputText] = useState<string>('');
  const [selectedSymptoms, setSelectedSymptoms] = useState<string[]>([]);
  const [painScale, setPainScale] = useState<number>(4);
  const [showRadiologyPreScan, setShowRadiologyPreScan] = useState<boolean>(false);
  const [attachedScan, setAttachedScan] = useState<CariesAnalysisResponse | null>(null);
  const [chatTurns, setChatTurns] = useState<ChatTurn[]>([]);

  const { data: clinicalContext, isLoading: loadingContext } = useQuery({
    queryKey: ['patient-ai-clinical-context'],
    queryFn: () => aiClinicalApi.getPatientClinicalContext(),
  });

  const askMutation = useMutation({
    mutationFn: (messageToSend: string) => {
      const highestSeverity = attachedScan?.detections.find(
        (d) => d.severity_code === 'D2_D3_DEEP_PULPAL'
      )
        ? 'D2_D3_DEEP_PULPAL'
        : attachedScan?.detections[0]?.severity_code;

      return aiClinicalApi.askClinicalAssistant({
        mode,
        message: messageToSend,
        selected_symptoms: mode === 'PRE_VISIT' ? selectedSymptoms : [],
        pain_scale: painScale,
        attached_caries_count: mode === 'PRE_VISIT' ? attachedScan?.caries_count : undefined,
        attached_highest_severity: mode === 'PRE_VISIT' ? highestSeverity : undefined,
      });
    },
    onSuccess: (res, sentMsg) => {
      setChatTurns((prev) => [
        ...prev,
        {
          id: `u-${Date.now()}`,
          sender: 'user',
          text: sentMsg,
          mode,
        },
        {
          id: `a-${Date.now() + 1}`,
          sender: 'assistant',
          text: res.assistant_reply_tr,
          mode: res.mode,
          responseMeta: res,
        },
      ]);
      setInputText('');
    },
  });

  const toggleSymptom = (key: string, samplePrompt: string) => {
    setSelectedSymptoms((prev) =>
      prev.includes(key) ? prev.filter((s) => s !== key) : [...prev, key]
    );
    if (!inputText.trim()) {
      setInputText(samplePrompt);
    }
  };

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = inputText.trim();
    if (!trimmed || askMutation.isPending) return;
    askMutation.mutate(trimmed);
  };

  return (
    <div className="space-y-6">
      {/* Üst Karşılama & Hasta Klinik Profil Hafızası */}
      <div className="bg-gradient-to-r from-slate-900 via-sky-950 to-slate-900 rounded-2xl p-6 text-white shadow-md border border-sky-800/40">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1.5">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-sky-500/20 border border-sky-400/30 text-sky-300 text-xs font-bold">
              <Bot className="w-4 h-4" />
              <span>Profil & Odontogram Hafızalı Klinik Karar Destek Asistanı</span>
            </div>
            <h1 className="text-2xl font-bold">
              {loadingContext
                ? 'Klinik Profiliniz Yükleniyor...'
                : `Merhaba, ${clinicalContext?.full_name || 'Değerli Hastamız'}`}
            </h1>
            <p className="text-xs sm:text-sm text-slate-300 max-w-2xl">
              Muayene öncesinde şikayetlerinizi ve röntgen/diş fotoğrafınızı analiz ederek aciliyet
              triyajınızı çıkarır; muayene sonrasında ise yapılan işlemlerinize ve reçetenize özel
              iyileşme takibi sağlar.
            </p>
          </div>

          <div className="flex items-center gap-2 bg-slate-900/80 p-1.5 rounded-xl border border-slate-700 self-start">
            <button
              type="button"
              onClick={() => setMode('PRE_VISIT')}
              className={`px-3.5 py-2 rounded-lg text-xs font-bold transition-colors ${
                mode === 'PRE_VISIT'
                  ? 'bg-sky-600 text-white shadow-xs'
                  : 'text-slate-300 hover:text-white'
              }`}
            >
              🩺 Muayene Öncesi Triyaj
            </button>
            <button
              type="button"
              onClick={() => setMode('POST_VISIT')}
              className={`px-3.5 py-2 rounded-lg text-xs font-bold transition-colors ${
                mode === 'POST_VISIT'
                  ? 'bg-emerald-600 text-white shadow-xs'
                  : 'text-slate-300 hover:text-white'
              }`}
            >
              💊 Muayene Sonrası Takip
            </button>
          </div>
        </div>

        {/* Canlı Tanınan Hasta Profil Özeti Şeridi */}
        {clinicalContext && (
          <div className="mt-5 pt-4 border-t border-slate-800 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
            <div className="bg-slate-900/70 p-3 rounded-xl border border-slate-800">
              <span className="text-slate-400 block text-[11px]">Aktif Odontogram Çürük Kaydı</span>
              <span className="font-bold text-white mt-0.5 block">
                {clinicalContext.active_caries_teeth.length > 0
                  ? clinicalContext.active_caries_teeth.map((t) => `Diş #${t}`).join(', ')
                  : 'Kayıtlı aktif çürük yok'}
              </span>
            </div>
            <div className="bg-slate-900/70 p-3 rounded-xl border border-slate-800">
              <span className="text-slate-400 block text-[11px]">Son Uygulanan Tedavi</span>
              <span className="font-bold text-emerald-300 mt-0.5 block truncate">
                {clinicalContext.recent_procedures[0] || 'Henüz işlem kaydı yok'}
              </span>
            </div>
            <div className="bg-slate-900/70 p-3 rounded-xl border border-slate-800">
              <span className="text-slate-400 block text-[11px]">Aktif Reçete / İlaç</span>
              <span className="font-bold text-sky-300 mt-0.5 block truncate">
                {clinicalContext.active_medications[0] || 'Aktif reçete kaydı yok'}
              </span>
            </div>
            <div className="bg-slate-900/70 p-3 rounded-xl border border-slate-800">
              <span className="text-slate-400 block text-[11px]">Tıbbi Uyarı & Alerji Hafızası</span>
              <span className="font-bold text-amber-300 mt-0.5 block truncate">
                {clinicalContext.known_allergies ||
                  clinicalContext.medical_alerts[0] ||
                  'Bilinen alerji kaydı yok'}
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Muayene Öncesi Opsiyonel Röntgen / Fotoğraf Çürük Ön-Taraması */}
      {mode === 'PRE_VISIT' && (
        <div className="space-y-3">
          <div className="flex items-center justify-between bg-white p-4 rounded-xl border border-sky-200 shadow-2xs">
            <div className="flex items-center gap-3">
              <Sparkles className="w-5 h-5 text-sky-600 shrink-0" />
              <div>
                <h2 className="text-sm font-bold text-gray-900">
                  AI Çürük & Röntgen Ön-Taraması Ekle (İsteğe Bağlı)
                </h2>
                <p className="text-xs text-gray-500">
                  Elinizde diş röntgeni veya ağız içi fotoğraf varsa taratıp triyaj skoruna dahil edebilirsiniz.
                </p>
              </div>
            </div>
            <Button
              variant={showRadiologyPreScan ? 'primary' : 'outline'}
              size="sm"
              onClick={() => setShowRadiologyPreScan(!showRadiologyPreScan)}
            >
              {showRadiologyPreScan ? 'Tarayıcıyı Gizle' : '🦷 Görüntü Tarat'}
            </Button>
          </div>

          {showRadiologyPreScan && (
            <AiRadiologyCariesPanel
              allowApplyToOdontogram={false}
              onAnalysisComplete={(res) => setAttachedScan(res)}
            />
          )}

          {attachedScan && (
            <div className="p-3 rounded-xl bg-sky-50 border border-sky-200 text-xs text-sky-900 flex items-center justify-between">
              <span>
                <strong>✓ Ön-Tarama Triyaja Bağlandı:</strong> {attachedScan.caries_count} olası çürük odağı (Risk:{' '}
                {attachedScan.overall_risk_level}) asistan değerlendirmesine otomatik aktarılacak.
              </span>
              <button
                type="button"
                onClick={() => setAttachedScan(null)}
                className="text-sky-700 underline font-semibold ml-2"
              >
                Temizle
              </button>
            </div>
          )}
        </div>
      )}

      {/* Sohbet & Triyaj Giriş Kartı */}
      <Card className="p-6 space-y-5">
        <div className="space-y-3">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2">
              {mode === 'PRE_VISIT' ? (
                <>
                  <Stethoscope className="w-4 h-4 text-sky-600" />
                  <span>Hızlı Semptom Seçimi (Muayene Öncesi)</span>
                </>
              ) : (
                <>
                  <Pill className="w-4 h-4 text-emerald-600" />
                  <span>Hızlı İyileşme Soruları (Muayene Sonrası)</span>
                </>
              )}
            </h2>

            <div className="flex items-center gap-2">
              <span className="text-xs font-semibold text-gray-600">
                Ağrı Şiddeti (VAS): {painScale}/10
              </span>
              <input
                type="range"
                min={0}
                max={10}
                value={painScale}
                onChange={(e) => setPainScale(Number(e.target.value))}
                className="w-28 accent-sky-600"
              />
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            {mode === 'PRE_VISIT'
              ? PRE_VISIT_QUICK_SYMPTOMS.map((sym) => {
                  const active = selectedSymptoms.includes(sym.key);
                  return (
                    <button
                      key={sym.key}
                      type="button"
                      onClick={() => toggleSymptom(sym.key, sym.prompt)}
                      className={`px-3 py-1.5 rounded-full text-xs font-semibold border transition-colors ${
                        active
                          ? 'bg-sky-600 text-white border-sky-600'
                          : 'bg-gray-50 text-gray-700 border-gray-200 hover:bg-gray-100'
                      }`}
                    >
                      {active ? '✓ ' : '+ '}
                      {sym.label}
                    </button>
                  );
                })
              : POST_VISIT_QUICK_PROMPTS.map((q) => (
                  <button
                    key={q.label}
                    type="button"
                    onClick={() => setInputText(q.prompt)}
                    className="px-3 py-1.5 rounded-full text-xs font-semibold border bg-emerald-50 text-emerald-800 border-emerald-200 hover:bg-emerald-100 transition-colors"
                  >
                    💬 {q.label}
                  </button>
                ))}
          </div>
        </div>

        {/* Mesaj Geçmişi */}
        {chatTurns.length > 0 && (
          <div className="space-y-4 max-h-[520px] overflow-y-auto p-4 bg-slate-50 rounded-2xl border border-slate-200">
            {chatTurns.map((turn) =>
              turn.sender === 'user' ? (
                <div key={turn.id} className="flex justify-end">
                  <div className="max-w-xl bg-sky-600 text-white px-4 py-3 rounded-2xl rounded-tr-xs text-sm shadow-2xs">
                    {turn.text}
                  </div>
                </div>
              ) : (
                <div
                  key={turn.id}
                  className="bg-white border border-gray-200 rounded-2xl p-4 shadow-2xs space-y-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-gray-100 pb-2.5">
                    <div className="flex items-center gap-2">
                      <Bot className="w-5 h-5 text-sky-600" />
                      <span className="text-xs font-bold text-gray-900">
                        Dentis AI Klinik Karar Özeti
                      </span>
                    </div>
                    {turn.responseMeta && (
                      <div className="flex items-center gap-2">
                        <Badge
                          variant={
                            turn.responseMeta.urgency_score >= 75
                              ? 'danger'
                              : turn.responseMeta.urgency_score >= 50
                                ? 'warning'
                                : 'success'
                          }
                        >
                          {turn.responseMeta.triage_badge_tr}
                        </Badge>
                        <span className="text-xs font-mono font-bold text-gray-700">
                          Skor: {turn.responseMeta.urgency_score}/100
                        </span>
                      </div>
                    )}
                  </div>

                  <p className="text-sm text-gray-800 leading-relaxed">{turn.text}</p>

                  {turn.responseMeta && turn.responseMeta.red_flag_alerts.length > 0 && (
                    <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 space-y-1.5">
                      {turn.responseMeta.red_flag_alerts.map((flag, i) => (
                        <div key={i} className="flex items-start gap-2 text-xs text-rose-800 font-medium">
                          <ShieldAlert className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
                          <span>{flag}</span>
                        </div>
                      ))}
                    </div>
                  )}

                  {turn.responseMeta && turn.responseMeta.probable_conditions.length > 0 && (
                    <div className="space-y-1.5">
                      <p className="text-xs font-bold text-gray-700 flex items-center gap-1.5">
                        <Activity className="w-3.5 h-3.5 text-sky-600" />
                        Klinik Ön Değerlendirme & Olasılık Dağılımı:
                      </p>
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                        {turn.responseMeta.probable_conditions.map((cond, idx) => (
                          <div
                            key={idx}
                            className="p-2.5 rounded-xl bg-slate-50 border border-slate-200 text-xs"
                          >
                            <div className="flex items-center justify-between font-bold text-gray-900">
                              <span>{cond.condition_name}</span>
                              <span className="text-sky-700">%{cond.probability_percent}</span>
                            </div>
                            <p className="text-[11px] text-gray-500 mt-0.5">{cond.rationale}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {turn.responseMeta && turn.responseMeta.action_checklist.length > 0 && (
                    <div className="space-y-1.5 pt-1">
                      <p className="text-xs font-bold text-gray-700">Size Özel Önerilen Adımlar:</p>
                      {turn.responseMeta.action_checklist.map((step, idx) => (
                        <div key={idx} className="flex items-start gap-2 text-xs text-gray-700">
                          <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                          <span>{step}</span>
                        </div>
                      ))}
                    </div>
                  )}

                  {turn.mode === 'PRE_VISIT' && (
                    <div className="pt-2 border-t border-gray-100 flex justify-end">
                      <Button
                        size="sm"
                        onClick={() => {
                          if (!turn.responseMeta) {
                            navigate('/patient/book');
                            return;
                          }
                          const params = new URLSearchParams({
                            department: turn.responseMeta.recommended_department,
                            urgency: String(turn.responseMeta.urgency_score),
                            badge: turn.responseMeta.triage_badge_tr,
                            summary: turn.text.slice(0, 180),
                          });
                          navigate(`/patient/book?${params.toString()}`);
                        }}
                        className="inline-flex items-center gap-1.5"
                      >
                        <CalendarPlus className="w-4 h-4" />
                        <span>
                          {turn.responseMeta
                            ? `Önerilen Branştan Randevu Al (${turn.responseMeta.recommended_department})`
                            : 'Önerilen Branştan Randevu Al'}
                        </span>
                      </Button>
                    </div>
                  )}
                </div>
              )
            )}
          </div>
        )}

        {/* Mesaj Gönderim Formu */}
        <form onSubmit={handleSend} className="flex flex-col sm:flex-row gap-3">
          <input
            type="text"
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            placeholder={
              mode === 'PRE_VISIT'
                ? 'Şikayetinizi yazın (Örn: Sol alt azı dişim soğukta sızlıyor ve gece zonkluyor)...'
                : 'Muayene sonrası sorunuzu yazın (Örn: Bugün yapılan kanal tedavisinden sonra hafif ağrı normal mi?)...'
            }
            className="flex-1 rounded-xl border border-gray-300 px-4 py-2.5 text-sm focus:border-sky-500 focus:outline-none"
          />
          <Button
            type="submit"
            disabled={!inputText.trim() || askMutation.isPending}
            className="inline-flex items-center justify-center gap-2 px-5"
          >
            {askMutation.isPending ? (
              <Spinner className="w-4 h-4" />
            ) : (
              <Send className="w-4 h-4" />
            )}
            <span>Değerlendir</span>
          </Button>
        </form>
      </Card>
    </div>
  );
};
