import React from 'react';
import { AlertCircle, User, Activity, Pill, AlertTriangle, FileText, Heart, ShieldAlert } from 'lucide-react';
import { PatientIntake, IntakeWarnings } from '../../types';
import { Badge } from '../ui/Badge';
import { Card } from '../ui/Card';

interface PatientIntakeSummaryProps {
  intake?: PatientIntake | null;
  warnings?: IntakeWarnings | null;
}

export const PatientIntakeSummary: React.FC<PatientIntakeSummaryProps> = ({ intake, warnings }) => {
  if (!intake) {
    return (
      <div className="p-6 bg-gray-50 border border-gray-200 text-gray-500 rounded-xl text-sm text-center italic">
        Henüz doldurulmuş bir anamnez / intake formu bulunmuyor.
      </div>
    );
  }

  // Safe object parsing helper
  const parseObj = (data: any): Record<string, any> => {
    if (!data) return {};
    if (typeof data === 'object' && !Array.isArray(data)) return data;
    if (typeof data === 'string') {
      try {
        const parsed = JSON.parse(data);
        return typeof parsed === 'object' ? parsed : { text: data };
      } catch {
        return { note: data };
      }
    }
    return {};
  };

  const formatValue = (val: any): string => {
    if (val === true) return 'Evet';
    if (val === false) return 'Hayır';
    if (val === null || val === undefined || val === '') return 'Belirtilmemiş';
    if (Array.isArray(val)) return val.length > 0 ? val.join(', ') : 'Belirtilmemiş';
    return String(val);
  };

  const personalInfo = parseObj(intake.personal_info);
  const medicalHistory = parseObj(intake.medical_history);
  const medications = parseObj(intake.medications);
  const allergies = parseObj(intake.allergies);
  const specialConditions = parseObj(intake.special_conditions);
  const dentalComplaint = parseObj(intake.dental_complaint);
  const lifestyle = parseObj(intake.lifestyle);

  // Extract arrays for badges/chips
  const extractItems = (obj: Record<string, any>): string[] => {
    const items: string[] = [];
    Object.entries(obj).forEach(([key, val]) => {
      if (Array.isArray(val)) {
        items.push(...val.map((i) => String(i)));
      } else if (val === true) {
        const label = key.replace(/_/g, ' ').replace(/\b\w/g, (l) => l.toUpperCase());
        items.push(label);
      } else if (typeof val === 'string' && val.trim() && val !== 'false' && val !== 'true') {
        items.push(`${key}: ${val}`);
      }
    });
    return items;
  };

  const allergyList = extractItems(allergies);
  const medicationList = extractItems(medications);

  return (
    <div className="space-y-4">
      {/* Prominent Risk Warning Banner */}
      {warnings && warnings.warning_list && warnings.warning_list.length > 0 && (
        <div className="p-4 bg-red-50 border-l-4 border-red-500 rounded-r-xl space-y-2 shadow-xs">
          <div className="flex items-center gap-2 text-red-900 font-bold text-xs uppercase tracking-wider">
            <ShieldAlert className="w-4 h-4 text-red-600 flex-shrink-0" />
            <span>Kritik Tıbbi Risk Uyarıları ({warnings.warning_list.length})</span>
          </div>
          <div className="flex flex-wrap gap-1.5 pt-1">
            {warnings.warning_list.map((warn, idx) => (
              <span
                key={idx}
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-red-100 text-red-900 border border-red-200"
              >
                <AlertCircle className="w-3.5 h-3.5 text-red-600" />
                {warn}
              </span>
            ))}
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
        {/* 1. Kişisel Bilgiler */}
        {Object.keys(personalInfo).length > 0 && (
          <Card className="p-4 space-y-3 bg-white border border-gray-200">
            <h4 className="font-bold text-gray-900 flex items-center gap-2 border-b pb-2 text-sm">
              <User className="w-4 h-4 text-sky-600" /> Kişisel Bilgiler
            </h4>
            <div className="grid grid-cols-2 gap-2 text-gray-700">
              {Object.entries(personalInfo).map(([k, v]) => (
                <div key={k} className="space-y-0.5">
                  <span className="text-gray-400 font-semibold block capitalize">
                    {k.replace(/_/g, ' ')}:
                  </span>
                  <span className="font-bold text-gray-800">{formatValue(v)}</span>
                </div>
              ))}
            </div>
          </Card>
        )}

        {/* 2. Tıbbi Geçmiş */}
        <Card className="p-4 space-y-3 bg-white border border-gray-200">
          <h4 className="font-bold text-gray-900 flex items-center gap-2 border-b pb-2 text-sm">
            <Activity className="w-4 h-4 text-emerald-600" /> Tıbbi Geçmiş
          </h4>
          {Object.keys(medicalHistory).length === 0 ? (
            <p className="text-gray-400 italic">Tıbbi hastalık kaydı bulunmuyor.</p>
          ) : (
            <div className="grid grid-cols-2 gap-2 text-gray-700">
              {Object.entries(medicalHistory).map(([k, v]) => (
                <div key={k} className="flex justify-between items-center bg-gray-50 p-2 rounded-md">
                  <span className="font-medium capitalize text-gray-700">{k.replace(/_/g, ' ')}:</span>
                  <Badge variant={v === true ? 'danger' : 'info'}>{formatValue(v)}</Badge>
                </div>
              ))}
            </div>
          )}
        </Card>

        {/* 3. Alerjiler */}
        <Card className="p-4 space-y-3 bg-white border border-gray-200">
          <h4 className="font-bold text-gray-900 flex items-center gap-2 border-b pb-2 text-sm">
            <AlertTriangle className="w-4 h-4 text-amber-600" /> Alerjiler
          </h4>
          {allergyList.length === 0 ? (
            <p className="text-gray-400 italic">Bilinen bir alerji kaydı bulunmuyor.</p>
          ) : (
            <div className="flex flex-wrap gap-1.5">
              {allergyList.map((item, i) => (
                <Badge key={i} variant="danger" className="text-xs px-2.5 py-1 font-bold">
                  ⚠ {item}
                </Badge>
              ))}
            </div>
          )}
        </Card>

        {/* 4. Kullanılan İlaçlar */}
        <Card className="p-4 space-y-3 bg-white border border-gray-200">
          <h4 className="font-bold text-gray-900 flex items-center gap-2 border-b pb-2 text-sm">
            <Pill className="w-4 h-4 text-indigo-600" /> Kullanılan İlaçlar
          </h4>
          {medicationList.length === 0 ? (
            <p className="text-gray-400 italic">Düzenli kullanılan ilaç bulunmuyor.</p>
          ) : (
            <div className="flex flex-wrap gap-1.5">
              {medicationList.map((item, i) => (
                <Badge key={i} variant="info" className="text-xs px-2.5 py-1 font-semibold">
                  💊 {item}
                </Badge>
              ))}
            </div>
          )}
        </Card>

        {/* 5. Özel Durumlar */}
        {Object.keys(specialConditions).length > 0 && (
          <Card className="p-4 space-y-3 bg-white border border-gray-200">
            <h4 className="font-bold text-gray-900 flex items-center gap-2 border-b pb-2 text-sm">
              <Heart className="w-4 h-4 text-rose-600" /> Özel Durumlar & Hamilelik
            </h4>
            <div className="grid grid-cols-2 gap-2 text-gray-700">
              {Object.entries(specialConditions).map(([k, v]) => (
                <div key={k} className="flex justify-between items-center bg-gray-50 p-2 rounded-md">
                  <span className="font-medium capitalize text-gray-700">{k.replace(/_/g, ' ')}:</span>
                  <Badge variant={v === true ? 'warning' : 'info'}>{formatValue(v)}</Badge>
                </div>
              ))}
            </div>
          </Card>
        )}

        {/* 6. Diş Şikayeti */}
        {Object.keys(dentalComplaint).length > 0 && (
          <Card className="p-4 space-y-3 bg-white border border-gray-200">
            <h4 className="font-bold text-gray-900 flex items-center gap-2 border-b pb-2 text-sm">
              <FileText className="w-4 h-4 text-emerald-600" /> Diş Şikayeti & Ağrı Notu
            </h4>
            <div className="space-y-2 text-gray-700">
              {Object.entries(dentalComplaint).map(([k, v]) => (
                <div key={k} className="space-y-0.5">
                  <span className="text-gray-400 font-semibold block capitalize">
                    {k.replace(/_/g, ' ')}:
                  </span>
                  <p className="font-bold text-gray-800 bg-gray-50 p-2 rounded-md">{formatValue(v)}</p>
                </div>
              ))}
            </div>
          </Card>
        )}

        {/* 7. Yaşam Tarzı / Risk Faktörleri */}
        {Object.keys(lifestyle).length > 0 && (
          <Card className="p-4 space-y-3 bg-white border border-gray-200 col-span-1 md:col-span-2">
            <h4 className="font-bold text-gray-900 flex items-center gap-2 border-b pb-2 text-sm">
              <Activity className="w-4 h-4 text-purple-600" /> Yaşam Tarzı & Alışkanlıklar
            </h4>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-gray-700">
              {Object.entries(lifestyle).map(([k, v]) => (
                <div key={k} className="flex justify-between items-center bg-gray-50 p-2 rounded-md">
                  <span className="font-medium capitalize text-gray-700">{k.replace(/_/g, ' ')}:</span>
                  <span className="font-bold text-gray-800">{formatValue(v)}</span>
                </div>
              ))}
            </div>
          </Card>
        )}
      </div>
    </div>
  );
};
