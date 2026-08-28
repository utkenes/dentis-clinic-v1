import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  FileText,
  User,
  Activity,
  Pill,
  AlertTriangle,
  Smile,
  CheckCircle2,
  Save,
  ArrowRight,
  ArrowLeft,
} from 'lucide-react';
import { Card } from '../../components/ui/Card';
import { Button } from '../../components/ui/Button';
import { Input } from '../../components/ui/Input';
import { Badge } from '../../components/ui/Badge';
import { Spinner } from '../../components/ui/Spinner';
import { PatientIntake, IntakeStatus } from '../../types';
import {
  getAppointmentIntake,
  saveDraftIntake,
  submitIntake,
} from '../../lib/api/phase13Api';

export const PatientIntakeFormPage: React.FC = () => {
  const { appointmentId } = useParams<{ appointmentId: string }>();
  const navigate = useNavigate();

  const [intake, setIntake] = useState<PatientIntake | null>(null);
  const [currentStep, setCurrentStep] = useState<number>(1);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [isSaving, setIsSaving] = useState<boolean>(false);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  // Form payload states
  const [personalInfo, setPersonalInfo] = useState<any>({});
  const [medicalHistory, setMedicalHistory] = useState<any>({});
  const [medications, setMedications] = useState<any>({});
  const [allergies, setAllergies] = useState<any>({});
  const [specialConditions, setSpecialConditions] = useState<any>({});
  const [dentalComplaint, setDentalComplaint] = useState<any>({});
  const [lifestyle, setLifestyle] = useState<any>({});

  const appId = appointmentId ? parseInt(appointmentId, 10) : 0;

  const fetchIntake = async () => {
    if (!appId) return;
    setIsLoading(true);
    try {
      const data = await getAppointmentIntake(appId);
      setIntake(data);
      if (data.personal_info) setPersonalInfo(data.personal_info);
      if (data.medical_history) setMedicalHistory(data.medical_history);
      if (data.medications) setMedications(data.medications);
      if (data.allergies) setAllergies(data.allergies);
      if (data.special_conditions) setSpecialConditions(data.special_conditions);
      if (data.dental_complaint) setDentalComplaint(data.dental_complaint);
      if (data.lifestyle) setLifestyle(data.lifestyle);
    } catch (err: any) {
      setMessage({ type: 'error', text: err.response?.data?.detail || 'Anamnez verileri yüklenemedi.' });
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchIntake();
  }, [appointmentId]);

  const getPayload = () => ({
    personal_info: personalInfo,
    medical_history: medicalHistory,
    medications: medications,
    allergies: allergies,
    special_conditions: specialConditions,
    dental_complaint: dentalComplaint,
    lifestyle: lifestyle,
  });

  const handleSaveDraft = async () => {
    setIsSaving(true);
    setMessage(null);
    try {
      const updated = await saveDraftIntake(appId, getPayload());
      setIntake(updated);
      setMessage({ type: 'success', text: 'Anamnez taslağı başarıyla kaydedildi.' });
    } catch (err: any) {
      setMessage({ type: 'error', text: err.response?.data?.detail || 'Taslak kaydedilemedi.' });
    } finally {
      setIsSaving(false);
    }
  };

  const handleSubmitFinal = async () => {
    if (!window.confirm('Anamnez formunu tamamlayıp kliniğe göndermek istediğinize emin misiniz?')) return;
    setIsSubmitting(true);
    setMessage(null);
    try {
      const updated = await submitIntake(appId, getPayload());
      setIntake(updated);
      setMessage({ type: 'success', text: 'Anamnez formunuz başarıyla tamamlandı ve kliniğe iletildi!' });
      setTimeout(() => navigate('/patient'), 1500);
    } catch (err: any) {
      setMessage({ type: 'error', text: err.response?.data?.detail || 'Form gönderilirken hata oluştu.' });
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isLoading) {
    return (
      <div className="flex justify-center py-12">
        <Spinner size="lg" />
      </div>
    );
  }

  const steps = [
    { num: 1, label: 'Kişisel Bilgiler', icon: User },
    { num: 2, label: 'Tıbbi Geçmiş', icon: Activity },
    { num: 3, label: 'İlaçlar', icon: Pill },
    { num: 4, label: 'Alerjiler', icon: AlertTriangle },
    { num: 5, label: 'Şikayet & Ağrı', icon: Smile },
    { num: 6, label: 'Yaşam Tarzı', icon: FileText },
    { num: 7, label: 'Özet & Gönder', icon: CheckCircle2 },
  ];

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between border-b pb-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Muayene Öncesi Anamnez Formu</h1>
          <p className="text-sm text-gray-500">
            Randevunuz öncesinde sağlığınızla ilgili bilgileri eksiksiz doldurmanız hekiminizin tedavisini kolaylaştırır.
          </p>
        </div>
        {intake && (
          <Badge variant={intake.status === IntakeStatus.COMPLETED || intake.status === IntakeStatus.REVIEWED ? 'success' : 'warning'}>
            {intake.status} (v{intake.version})
          </Badge>
        )}
      </div>

      {message && (
        <div className={`p-4 rounded-xl text-sm font-medium ${message.type === 'success' ? 'bg-emerald-50 text-emerald-800 border border-emerald-200' : 'bg-red-50 text-red-800 border border-red-200'}`}>
          {message.text}
        </div>
      )}

      {/* Stepper Bar */}
      <div className="grid grid-cols-7 gap-1 bg-white p-3 rounded-2xl border shadow-sm">
        {steps.map((step) => {
          const Icon = step.icon;
          const isActive = currentStep === step.num;
          return (
            <button
              key={step.num}
              onClick={() => setCurrentStep(step.num)}
              className={`flex flex-col items-center py-2 px-1 rounded-xl text-xs font-semibold transition-all ${
                isActive
                  ? 'bg-sky-600 text-white shadow-sm'
                  : 'text-gray-600 hover:bg-gray-100'
              }`}
            >
              <Icon className="w-4 h-4 mb-1" />
              <span className="hidden sm:inline text-[11px] truncate max-w-[80px]">{step.label}</span>
              <span className="sm:hidden">{step.num}</span>
            </button>
          );
        })}
      </div>

      {/* Step Content */}
      <Card className="p-6 space-y-6">
        {currentStep === 1 && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-gray-900 border-b pb-2">1. Kişisel & İletişim Bilgileri</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Ad Soyad</label>
                <Input
                  type="text"
                  value={`${personalInfo.first_name || ''} ${personalInfo.last_name || ''}`}
                  disabled
                  className="bg-gray-100"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Doğum Tarihi</label>
                <Input
                  type="date"
                  value={personalInfo.dob || ''}
                  onChange={(e) => setPersonalInfo({ ...personalInfo, dob: e.target.value })}
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Telefon</label>
                <Input
                  type="text"
                  value={personalInfo.phone || ''}
                  onChange={(e) => setPersonalInfo({ ...personalInfo, phone: e.target.value })}
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Acil Durum Yakını & Telefonu</label>
                <Input
                  type="text"
                  placeholder="Örn: Mehmet Can (Eşi) - 0532..."
                  value={personalInfo.emergency_contact || ''}
                  onChange={(e) => setPersonalInfo({ ...personalInfo, emergency_contact: e.target.value })}
                />
              </div>
            </div>
          </div>
        )}

        {currentStep === 2 && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-gray-900 border-b pb-2">2. Tıbbi Geçmiş & Hastalıklar</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
              <label className="flex items-center gap-2 p-3 bg-gray-50 rounded-lg border cursor-pointer">
                <input
                  type="checkbox"
                  checked={!!medicalHistory.diabetes}
                  onChange={(e) => setMedicalHistory({ ...medicalHistory, diabetes: e.target.checked })}
                  className="w-4 h-4 text-sky-600 rounded"
                />
                <span>Diyabet (Şeker Hastalığı)</span>
              </label>

              <label className="flex items-center gap-2 p-3 bg-gray-50 rounded-lg border cursor-pointer">
                <input
                  type="checkbox"
                  checked={!!medicalHistory.heart_disease}
                  onChange={(e) => setMedicalHistory({ ...medicalHistory, heart_disease: e.target.checked })}
                  className="w-4 h-4 text-sky-600 rounded"
                />
                <span>Kalp Rahatsızlığı / Kalp Kapakçığı</span>
              </label>

              <label className="flex items-center gap-2 p-3 bg-gray-50 rounded-lg border cursor-pointer">
                <input
                  type="checkbox"
                  checked={!!medicalHistory.hypertension}
                  onChange={(e) => setMedicalHistory({ ...medicalHistory, hypertension: e.target.checked })}
                  className="w-4 h-4 text-sky-600 rounded"
                />
                <span>Yüksek Tansiyon (Hipertansiyon)</span>
              </label>

              <label className="flex items-center gap-2 p-3 bg-gray-50 rounded-lg border cursor-pointer">
                <input
                  type="checkbox"
                  checked={!!medicalHistory.bleeding_disorder}
                  onChange={(e) => setMedicalHistory({ ...medicalHistory, bleeding_disorder: e.target.checked })}
                  className="w-4 h-4 text-sky-600 rounded"
                />
                <span>Kanama / Pıhtılaşma Bozukluğu</span>
              </label>

              <label className="flex items-center gap-2 p-3 bg-gray-50 rounded-lg border cursor-pointer">
                <input
                  type="checkbox"
                  checked={!!medicalHistory.epilepsy}
                  onChange={(e) => setMedicalHistory({ ...medicalHistory, epilepsy: e.target.checked })}
                  className="w-4 h-4 text-sky-600 rounded"
                />
                <span>Epilepsi / Sara</span>
              </label>

              <label className="flex items-center gap-2 p-3 bg-gray-50 rounded-lg border cursor-pointer">
                <input
                  type="checkbox"
                  checked={!!medicalHistory.asthma}
                  onChange={(e) => setMedicalHistory({ ...medicalHistory, asthma: e.target.checked })}
                  className="w-4 h-4 text-sky-600 rounded"
                />
                <span>Astım / Solunum Rahatsızlığı</span>
              </label>
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Geçirilen Operasyonlar / Ameliyatlar</label>
              <textarea
                className="w-full rounded-lg border p-2.5 text-sm"
                placeholder="Varsa önceki ameliyatlarınızı yazınız..."
                value={medicalHistory.past_surgeries || ''}
                onChange={(e) => setMedicalHistory({ ...medicalHistory, past_surgeries: e.target.value })}
              />
            </div>
          </div>
        )}

        {currentStep === 3 && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-gray-900 border-b pb-2">3. Kullanılan İlaçlar</h2>
            <div className="space-y-3">
              <label className="flex items-center gap-2 p-3 bg-amber-50 border border-amber-200 rounded-lg cursor-pointer text-sm font-semibold text-amber-900">
                <input
                  type="checkbox"
                  checked={!!medications.blood_thinners}
                  onChange={(e) => setMedications({ ...medications, blood_thinners: e.target.checked })}
                  className="w-4 h-4 text-amber-600 rounded"
                />
                <span>Kan Sulandırıcı İlaç Kullanıyorum (Aspirin, Coumadin, Plavix vb.)</span>
              </label>

              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Düzenli Kullanılan İlaçlar</label>
                <textarea
                  className="w-full rounded-lg border p-2.5 text-sm min-h-[80px]"
                  placeholder="İlaç isimleri ve dozajları..."
                  value={medications.regular_medications || ''}
                  onChange={(e) => setMedications({ ...medications, regular_medications: e.target.value })}
                />
              </div>
            </div>
          </div>
        )}

        {currentStep === 4 && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-gray-900 border-b pb-2">4. Alerjiler</h2>
            <div className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">İlaç Alerjisi (Penisilin vb.)</label>
                <Input
                  type="text"
                  placeholder="Alerjiniz olan ilaçlar..."
                  value={allergies.medication_allergies || ''}
                  onChange={(e) => setAllergies({ ...allergies, medication_allergies: e.target.value })}
                />
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
                <label className="flex items-center gap-2 p-3 bg-gray-50 border rounded-lg cursor-pointer">
                  <input
                    type="checkbox"
                    checked={!!allergies.latex_allergy}
                    onChange={(e) => setAllergies({ ...allergies, latex_allergy: e.target.checked })}
                    className="w-4 h-4 text-sky-600 rounded"
                  />
                  <span>Lateks / Eldiven Alerjisi</span>
                </label>
                <label className="flex items-center gap-2 p-3 bg-gray-50 border rounded-lg cursor-pointer">
                  <input
                    type="checkbox"
                    checked={!!allergies.local_anesthetic_allergy}
                    onChange={(e) => setAllergies({ ...allergies, local_anesthetic_allergy: e.target.checked })}
                    className="w-4 h-4 text-sky-600 rounded"
                  />
                  <span>Lokal Anestezi / İğne Alerjisi</span>
                </label>
              </div>
            </div>
          </div>
        )}

        {currentStep === 5 && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-gray-900 border-b pb-2">5. Şikayet & Ağrı Durumu</h2>
            <div className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Birincil Şikayetiniz</label>
                <Input
                  type="text"
                  placeholder="Örn: Sağ alt azı dişimde şiddetli ağrı ve sıcak hassasiyeti var"
                  value={dentalComplaint.primary_complaint || ''}
                  onChange={(e) => setDentalComplaint({ ...dentalComplaint, primary_complaint: e.target.value })}
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Ağrı Şiddeti (1 - 10)</label>
                <Input
                  type="number"
                  min="1"
                  max="10"
                  value={dentalComplaint.pain_severity || ''}
                  onChange={(e) => setDentalComplaint({ ...dentalComplaint, pain_severity: e.target.value })}
                />
              </div>
            </div>
          </div>
        )}

        {currentStep === 6 && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-gray-900 border-b pb-2">6. Yaşam Tarzı & Alışkanlıklar</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
              <label className="flex items-center gap-2 p-3 bg-gray-50 border rounded-lg cursor-pointer">
                <input
                  type="checkbox"
                  checked={!!lifestyle.smoking}
                  onChange={(e) => setLifestyle({ ...lifestyle, smoking: e.target.checked })}
                  className="w-4 h-4 text-sky-600 rounded"
                />
                <span>Sigara / Tütün Kullanımı</span>
              </label>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Diş Fırçalama Sıklığı</label>
                <Input
                  type="text"
                  placeholder="Günde 2 kez..."
                  value={lifestyle.brushing_frequency || ''}
                  onChange={(e) => setLifestyle({ ...lifestyle, brushing_frequency: e.target.value })}
                />
              </div>
            </div>
          </div>
        )}

        {currentStep === 7 && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-gray-900 border-b pb-2">7. Özet & Gönderim</h2>
            <div className="p-4 bg-sky-50 border border-sky-200 rounded-xl text-sm text-sky-900 space-y-2">
              <p className="font-semibold">Form Tamamlandı!</p>
              <p>
                Doldurduğunuz bilgiler hekiminiz tarafından muayene öncesinde incelenecektir. Bilgilerinizin doğruluğunu onayladıktan sonra formu kliniğe iletebilirsiniz.
              </p>
            </div>
          </div>
        )}

        {/* Form Controls */}
        <div className="flex justify-between items-center pt-4 border-t">
          <Button
            type="button"
            variant="outline"
            onClick={() => setCurrentStep((prev) => Math.max(1, prev - 1))}
            disabled={currentStep === 1}
          >
            <ArrowLeft className="w-4 h-4 mr-1.5" /> Geri
          </Button>

          <div className="flex gap-2">
            <Button type="button" variant="outline" onClick={handleSaveDraft} disabled={isSaving}>
              <Save className="w-4 h-4 mr-1.5 text-sky-600" />
              {isSaving ? 'Kaydediliyor...' : 'Taslak Kaydet'}
            </Button>

            {currentStep < 7 ? (
              <Button type="button" onClick={() => setCurrentStep((prev) => Math.min(7, prev + 1))} className="bg-sky-600 hover:bg-sky-700 text-white">
                İleri <ArrowRight className="w-4 h-4 ml-1.5" />
              </Button>
            ) : (
              <Button type="button" onClick={handleSubmitFinal} disabled={isSubmitting} className="bg-emerald-600 hover:bg-emerald-700 text-white">
                <CheckCircle2 className="w-4 h-4 mr-1.5" />
                {isSubmitting ? 'Gönderiliyor...' : 'Formu Kliniğe Gönder'}
              </Button>
            )}
          </div>
        </div>
      </Card>
    </div>
  );
};
