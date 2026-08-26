import React, { useState } from 'react';
import { ToothFinding, FindingType } from '../../types/clinical';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Plus, Trash2, ShieldAlert } from 'lucide-react';

interface OdontogramChartProps {
  findings: ToothFinding[];
  onSelectTooth: (toothNumber: number) => void;
  onAddFinding: (toothNumber: number) => void;
  onDeleteFinding: (findingId: number) => void;
}

const PERMANENT_UPPER_RIGHT = [18, 17, 16, 15, 14, 13, 12, 11];
const PERMANENT_UPPER_LEFT = [21, 22, 23, 24, 25, 26, 27, 28];
const PERMANENT_LOWER_RIGHT = [48, 47, 46, 45, 44, 43, 42, 41];
const PERMANENT_LOWER_LEFT = [31, 32, 33, 34, 35, 36, 37, 38];

const DECIDUOUS_UPPER_RIGHT = [55, 54, 53, 52, 51];
const DECIDUOUS_UPPER_LEFT = [61, 62, 63, 64, 65];
const DECIDUOUS_LOWER_RIGHT = [85, 84, 83, 82, 81];
const DECIDUOUS_LOWER_LEFT = [71, 72, 73, 74, 75];

export const getFindingBadgeVariant = (type: FindingType): 'danger' | 'warning' | 'info' | 'success' | 'default' => {
  switch (type) {
    case 'caries':
    case 'extraction_required':
    case 'fracture':
      return 'danger';
    case 'filling':
    case 'crown':
    case 'root_canal':
    case 'bridge':
      return 'warning';
    case 'implant':
    case 'periodontal_issue':
      return 'info';
    case 'healthy':
      return 'success';
    default:
      return 'default';
  }
};

export const getFindingLabel = (type: FindingType): string => {
  const map: Record<FindingType, string> = {
    healthy: 'Sağlıklı',
    caries: 'Çürük',
    filling: 'Dolgu',
    crown: 'Kuron (Kaplama)',
    implant: 'İmplant',
    missing: 'Eksik Diş',
    extraction_required: 'Çekim Gerekli',
    root_canal: 'Kanal Tedavisi',
    bridge: 'Köprü',
    fracture: 'Kırık',
    periodontal_issue: 'Diş Eti Problemi',
    other: 'Diğer',
  };
  return map[type] || type;
};

export const OdontogramChart: React.FC<OdontogramChartProps> = ({
  findings,
  onSelectTooth,
  onAddFinding,
  onDeleteFinding,
}) => {
  const [selectedTooth, setSelectedTooth] = useState<number | null>(16);
  const [showPrimary, setShowPrimary] = useState<boolean>(false);

  const getFindingsForTooth = (toothNumber: number) => {
    return findings.filter((f) => f.tooth_number === toothNumber);
  };

  const handleToothClick = (toothNumber: number) => {
    setSelectedTooth(toothNumber);
    onSelectTooth(toothNumber);
  };

  const renderToothCell = (toothNum: number) => {
    const toothFindings = getFindingsForTooth(toothNum);
    const hasFindings = toothFindings.length > 0;
    const isSelected = selectedTooth === toothNum;

    let borderClass = 'border-gray-200 bg-white hover:border-sky-400 hover:bg-sky-50';
    if (isSelected) {
      borderClass = 'border-sky-600 bg-sky-100 ring-2 ring-sky-500 ring-offset-1';
    } else if (hasFindings) {
      const mainFinding = toothFindings[0].finding_type;
      if (['caries', 'extraction_required', 'fracture'].includes(mainFinding)) {
        borderClass = 'border-rose-400 bg-rose-50 hover:bg-rose-100';
      } else if (['filling', 'crown', 'root_canal', 'bridge'].includes(mainFinding)) {
        borderClass = 'border-amber-400 bg-amber-50 hover:bg-amber-100';
      } else {
        borderClass = 'border-emerald-400 bg-emerald-50 hover:bg-emerald-100';
      }
    }

    return (
      <button
        key={toothNum}
        type="button"
        onClick={() => handleToothClick(toothNum)}
        className={`w-11 h-14 rounded-lg border-2 flex flex-col items-center justify-between p-1 transition-all text-xs font-semibold select-none relative ${borderClass}`}
        title={`Diş #${toothNum} (${toothFindings.length} bulgu)`}
      >
        <span className="text-[10px] text-gray-500">{toothNum}</span>

        <div className="w-5 h-5 rounded-full border border-gray-300 flex items-center justify-center text-[10px] bg-white shadow-xs">
          {hasFindings ? (
            <span className="w-2.5 h-2.5 rounded-full bg-rose-500 inline-block" />
          ) : (
            <span className="text-gray-300 font-normal">•</span>
          )}
        </div>

        {hasFindings ? (
          <span className="text-[9px] px-1 bg-rose-100 text-rose-700 font-bold rounded-full">
            {toothFindings.length}
          </span>
        ) : (
          <span className="text-[9px] text-gray-400">#</span>
        )}
      </button>
    );
  };

  const selectedFindings = selectedTooth ? getFindingsForTooth(selectedTooth) : [];

  return (
    <div className="space-y-6">
      {/* Header controls & Primary teeth toggle */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-slate-50 p-3.5 rounded-xl border border-slate-200">
        <div>
          <h3 className="text-sm font-bold text-gray-900">Diş Şeması (Odontogram - FDI Notation)</h3>
          <p className="text-xs text-gray-500">Mevcut bulguları ve planlanan müdahaleleri diş bazında görüntüleyin.</p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant={showPrimary ? 'primary' : 'outline'}
            size="sm"
            onClick={() => setShowPrimary(!showPrimary)}
            className="text-xs"
          >
            {showPrimary ? 'Süt Dişlerini Gizle (51-85)' : 'Süt Dişlerini Göster (51-85)'}
          </Button>
        </div>
      </div>

      {/* Visual Dental Arch */}
      <div className="overflow-x-auto pb-3 pt-1">
        <div className="min-w-[680px] space-y-6 p-4 bg-white rounded-2xl border border-gray-200 shadow-xs">
          {/* Upper Jaw (Üst Çene) */}
          <div className="space-y-2">
            <div className="text-center text-xs font-bold uppercase tracking-wider text-slate-500 bg-slate-100 py-1 rounded-md">
              Üst Çene (Upper Arch)
            </div>
            
            {showPrimary && (
              <div className="flex justify-center gap-6 py-1 bg-amber-50/50 rounded-lg">
                <div className="flex gap-1.5">{DECIDUOUS_UPPER_RIGHT.map(renderToothCell)}</div>
                <div className="w-px bg-amber-200" />
                <div className="flex gap-1.5">{DECIDUOUS_UPPER_LEFT.map(renderToothCell)}</div>
              </div>
            )}

            <div className="flex justify-center gap-6">
              <div className="flex gap-1.5">
                <div className="text-[10px] text-gray-400 font-bold self-center pr-1">Q1 (18-11)</div>
                {PERMANENT_UPPER_RIGHT.map(renderToothCell)}
              </div>
              <div className="w-px bg-gray-300" />
              <div className="flex gap-1.5">
                {PERMANENT_UPPER_LEFT.map(renderToothCell)}
                <div className="text-[10px] text-gray-400 font-bold self-center pl-1">Q2 (21-28)</div>
              </div>
            </div>
          </div>

          <div className="border-b border-dashed border-gray-200" />

          {/* Lower Jaw (Alt Çene) */}
          <div className="space-y-2">
            <div className="flex justify-center gap-6">
              <div className="flex gap-1.5">
                <div className="text-[10px] text-gray-400 font-bold self-center pr-1">Q4 (48-41)</div>
                {PERMANENT_LOWER_RIGHT.map(renderToothCell)}
              </div>
              <div className="w-px bg-gray-300" />
              <div className="flex gap-1.5">
                {PERMANENT_LOWER_LEFT.map(renderToothCell)}
                <div className="text-[10px] text-gray-400 font-bold self-center pl-1">Q3 (31-38)</div>
              </div>
            </div>

            {showPrimary && (
              <div className="flex justify-center gap-6 py-1 bg-amber-50/50 rounded-lg">
                <div className="flex gap-1.5">{DECIDUOUS_LOWER_RIGHT.map(renderToothCell)}</div>
                <div className="w-px bg-amber-200" />
                <div className="flex gap-1.5">{DECIDUOUS_LOWER_LEFT.map(renderToothCell)}</div>
              </div>
            )}

            <div className="text-center text-xs font-bold uppercase tracking-wider text-slate-500 bg-slate-100 py-1 rounded-md">
              Alt Çene (Lower Arch)
            </div>
          </div>
        </div>
      </div>

      {/* Selected Tooth Detail Panel */}
      {selectedTooth && (
        <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="w-8 h-8 rounded-lg bg-sky-600 text-white font-bold text-sm flex items-center justify-center shadow-xs">
                {selectedTooth}
              </span>
              <div>
                <h4 className="text-sm font-bold text-gray-900">Diş #{selectedTooth} Klinik Bulguları</h4>
                <p className="text-xs text-gray-500">
                  {selectedFindings.length > 0
                    ? `${selectedFindings.length} aktif bulgu bulundu.`
                    : 'Bu diş için henüz kaydedilmiş bulgu yok.'}
                </p>
              </div>
            </div>

            <Button
              variant="primary"
              size="sm"
              onClick={() => onAddFinding(selectedTooth)}
              className="text-xs"
            >
              <Plus className="w-3.5 h-3.5 mr-1" /> Bulgu Ekle
            </Button>
          </div>

          {selectedFindings.length > 0 ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-2">
              {selectedFindings.map((finding) => (
                <div
                  key={finding.id}
                  className="bg-white border border-gray-200 rounded-lg p-3 flex items-start justify-between gap-2 shadow-2xs"
                >
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <Badge variant={getFindingBadgeVariant(finding.finding_type)}>
                        {getFindingLabel(finding.finding_type)}
                      </Badge>
                      {finding.surface && (
                        <span className="text-[11px] font-medium text-gray-600 uppercase bg-gray-100 px-1.5 py-0.5 rounded">
                          {finding.surface}
                        </span>
                      )}
                    </div>
                    {finding.notes && <p className="text-xs text-gray-600 mt-1">{finding.notes}</p>}
                    <p className="text-[10px] text-gray-400">
                      Tarih: {new Date(finding.created_at).toLocaleDateString('tr-TR')}
                    </p>
                  </div>

                  <button
                    type="button"
                    onClick={() => onDeleteFinding(finding.id)}
                    className="text-gray-400 hover:text-rose-600 p-1 rounded-md hover:bg-rose-50 transition-colors"
                    title="Bulguyu Sil"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          ) : (
            <div className="bg-white border border-dashed border-gray-200 rounded-lg p-4 text-center">
              <ShieldAlert className="w-5 h-5 text-gray-400 mx-auto mb-1" />
              <p className="text-xs text-gray-500">Diş #{selectedTooth} sağlıklı veya bulgu girişi yapılmamış.</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
