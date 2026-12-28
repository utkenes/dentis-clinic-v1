import 'dart:convert';
import 'dart:typed_data';
import 'package:flutter/material.dart';
import '../../core/network/api_client.dart';

class AiAssistantScreen extends StatefulWidget {
  const AiAssistantScreen({super.key});

  @override
  State<AiAssistantScreen> createState() => _AiAssistantScreenState();
}

class _AiAssistantScreenState extends State<AiAssistantScreen> {
  final ApiClient _apiClient = ApiClient();
  final TextEditingController _messageController = TextEditingController();

  String _mode = 'PRE_VISIT';
  double _painScale = 4;
  bool _loadingContext = true;
  bool _sending = false;
  Map<String, dynamic>? _clinicalContext;
  final Set<String> _selectedSymptoms = {};
  final List<Map<String, dynamic>> _turns = [];

  // Phase 24: Mobil AI Röntgen & Diş Fotoğrafı Çürük Tarayıcı State
  bool _showRadiologyScanner = false;
  bool _analyzingImage = false;
  String _activeImageLayer = 'annotated'; // annotated | segmentation | heatmap | clahe
  Map<String, dynamic>? _attachedAnalysis;

  static const List<Map<String, String>> _radiologyPresets = [
    {
      'id': 'bitewing_molar_caries',
      'label': '🦷 Bitewing Azı Çürüğü',
    },
    {
      'id': 'panoramic_deep_pulpitis',
      'label': '🔬 Derin Pulpa Riski (#36)',
    },
    {
      'id': 'multi_caries_screening',
      'label': '📊 Çoklu Çürük Taraması',
    },
    {
      'id': 'intraoral_occlusal_caries',
      'label': '📸 Renkli Ağız İçi Fotoğraf',
    },
  ];

  static const List<Map<String, String>> _preVisitChips = [
    {
      'key': 'cold_sweet_sensitivity',
      'label': 'Soğuk / Tatlı Sızlaması',
      'prompt': 'Sol arka dişimde soğuk su içerken sızlama oluyor.',
    },
    {
      'key': 'spontaneous_night_pain',
      'label': 'Gece Uyandıran Zonklama',
      'prompt': 'Gece uykudan uyandıran zonklayıcı diş ağrım var.',
    },
    {
      'key': 'broken_filling_tooth',
      'label': 'Düşen Dolgu / Kırık',
      'prompt': 'Eski dolgum düştü ve çiğnerken batma hissediyorum.',
    },
    {
      'key': 'facial_swelling_fever',
      'label': 'Şişlik / Ateş',
      'prompt': 'Yanağımda şişlik ve hafif ateş başladı.',
    },
  ];

  static const List<Map<String, String>> _postVisitChips = [
    {
      'label': 'İşlem sonrası sızlama',
      'prompt': 'Son işlemimden sonra hafif çiğneme hassasiyeti normal midir?',
    },
    {
      'label': 'Dolgu yüksekliği',
      'prompt': 'Yapılan dolgudan sonra dişimi kapatınca yükseklik hissediyorum.',
    },
    {
      'label': 'Çekim sonrası kanama',
      'prompt': 'Diş çekimi sonrası sızıntı şeklinde kanama devam ediyor.',
    },
  ];

  @override
  void initState() {
    super.initState();
    _loadContext();
  }

  @override
  void dispose() {
    _messageController.dispose();
    super.dispose();
  }

  Future<void> _loadContext() async {
    try {
      final res = await _apiClient.getPatientAiClinicalContext();
      if (mounted && res.data is Map<String, dynamic>) {
        setState(() {
          _clinicalContext = res.data as Map<String, dynamic>;
          _loadingContext = false;
        });
        return;
      }
    } catch (_) {}
    if (mounted) {
      setState(() {
        _loadingContext = false;
      });
    }
  }

  Future<void> _runPresetRadiologyScan(String presetId) async {
    if (_analyzingImage) return;
    setState(() {
      _analyzingImage = true;
    });
    try {
      final res = await _apiClient.analyzePresetRadiograph(presetId);
      if (mounted && res.data is Map<String, dynamic>) {
        final payload = res.data as Map<String, dynamic>;
        final analysis = payload['analysis'] as Map<String, dynamic>?;
        if (analysis != null) {
          setState(() {
            _attachedAnalysis = analysis;
            _activeImageLayer = 'annotated';
          });
        }
      }
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('AI röntgen tarama servisine şu an ulaşılamadı.'),
          ),
        );
      }
    } finally {
      if (mounted) {
        setState(() {
          _analyzingImage = false;
        });
      }
    }
  }

  Uint8List? _decodeDataUrlBytes(String? dataUrl) {
    if (dataUrl == null || !dataUrl.contains(',')) return null;
    try {
      final b64 = dataUrl.split(',').last;
      return base64Decode(b64);
    } catch (_) {
      return null;
    }
  }

  String? _resolveHighestSeverity(Map<String, dynamic>? analysis) {
    if (analysis == null) return null;
    final dets = (analysis['detections'] as List?) ?? const [];
    for (final d in dets) {
      if (d is Map && d['severity_code'] == 'D2_D3_DEEP_PULPAL') {
        return 'D2_D3_DEEP_PULPAL';
      }
    }
    if (dets.isNotEmpty && dets.first is Map) {
      return dets.first['severity_code']?.toString();
    }
    return null;
  }

  Future<void> _sendMessage() async {
    final text = _messageController.text.trim();
    if (text.isEmpty || _sending) return;

    setState(() {
      _sending = true;
      _turns.add({'sender': 'user', 'text': text});
      _messageController.clear();
    });

    try {
      final attachedCount = _mode == 'PRE_VISIT'
          ? (_attachedAnalysis?['caries_count'] as int?)
          : null;
      final highestSev = _mode == 'PRE_VISIT'
          ? _resolveHighestSeverity(_attachedAnalysis)
          : null;

      final res = await _apiClient.askClinicalAssistant(
        mode: _mode,
        message: text,
        painScale: _painScale.round(),
        selectedSymptoms:
            _mode == 'PRE_VISIT' ? _selectedSymptoms.toList() : const [],
        attachedCariesCount: attachedCount,
        attachedHighestSeverity: highestSev,
      );
      if (mounted && res.data is Map<String, dynamic>) {
        final data = res.data as Map<String, dynamic>;
        setState(() {
          _turns.add({
            'sender': 'assistant',
            'text': data['assistant_reply_tr'] ?? '',
            'meta': data,
          });
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _turns.add({
            'sender': 'assistant',
            'text':
                'Klinik asistan servisine şu an ulaşılamadı. Lütfen bağlantınızı kontrol edin.',
          });
        });
      }
    } finally {
      if (mounted) {
        setState(() {
          _sending = false;
        });
      }
    }
  }

  Widget _buildMobileRadiologyCard(ThemeData theme) {
    final detections =
        (_attachedAnalysis?['detections'] as List?) ?? const [];
    String? activeDataUrl;
    if (_attachedAnalysis != null) {
      switch (_activeImageLayer) {
        case 'segmentation':
          activeDataUrl =
              _attachedAnalysis!['segmentation_image_data_url']?.toString();
          break;
        case 'heatmap':
          activeDataUrl =
              _attachedAnalysis!['heatmap_image_data_url']?.toString();
          break;
        case 'clahe':
          activeDataUrl =
              _attachedAnalysis!['clahe_image_data_url']?.toString();
          break;
        default:
          activeDataUrl =
              _attachedAnalysis!['annotated_image_data_url']?.toString();
      }
    }
    final imageBytes = _decodeDataUrlBytes(activeDataUrl);

    return Container(
      margin: const EdgeInsets.only(bottom: 14),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: const Color(0xFF0B1120),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.lightBlueAccent.withAlpha(80)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Flexible(
                child: Text(
                  '🦷 AI Röntgen & Diş Çürük Tarayıcı (Watershed + CLAHE)',
                  style: TextStyle(
                    color: Colors.white,
                    fontWeight: FontWeight.bold,
                    fontSize: 13,
                  ),
                ),
              ),
              TextButton(
                onPressed: () {
                  setState(() {
                    _showRadiologyScanner = !_showRadiologyScanner;
                  });
                },
                child: Text(
                  _showRadiologyScanner ? 'Gizle' : 'Tarat',
                  style: const TextStyle(color: Colors.lightBlueAccent),
                ),
              ),
            ],
          ),
          if (_showRadiologyScanner) ...[
            const Text(
              'Örnek röntgen veya ağız içi fotoğraf seçerek çok katmanlı çürük analizini çalıştırın; bulgular triyaj skorunuza otomatik eklenir.',
              style: TextStyle(color: Colors.white70, fontSize: 11),
            ),
            const SizedBox(height: 10),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: _radiologyPresets.map((preset) {
                return ActionChip(
                  backgroundColor: const Color(0xFF1E293B),
                  label: Text(
                    preset['label']!,
                    style: const TextStyle(color: Colors.white, fontSize: 11),
                  ),
                  onPressed: _analyzingImage
                      ? null
                      : () => _runPresetRadiologyScan(preset['id']!),
                );
              }).toList(),
            ),
            if (_analyzingImage) ...[
              const SizedBox(height: 14),
              const Center(
                child: CircularProgressIndicator(color: Colors.lightBlueAccent),
              ),
            ],
            if (!_analyzingImage && _attachedAnalysis != null) ...[
              const SizedBox(height: 12),
              SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: Row(
                  children: [
                    _buildLayerChip('annotated', 'AI Kutular'),
                    const SizedBox(width: 6),
                    _buildLayerChip('segmentation', 'Kuron & Pulpa'),
                    const SizedBox(width: 6),
                    _buildLayerChip('heatmap', 'Isı Haritası'),
                    const SizedBox(width: 6),
                    _buildLayerChip('clahe', 'CLAHE'),
                  ],
                ),
              ),
              const SizedBox(height: 10),
              if (imageBytes != null)
                ClipRRect(
                  borderRadius: BorderRadius.circular(12),
                  child: Image.memory(
                    imageBytes,
                    fit: BoxFit.contain,
                  ),
                ),
              const SizedBox(height: 10),
              Text(
                _attachedAnalysis!['summary_tr']?.toString() ?? '',
                style: const TextStyle(color: Colors.white, fontSize: 12),
              ),
              const SizedBox(height: 8),
              ...detections.map((d) {
                if (d is! Map) return const SizedBox.shrink();
                final tooth = d['estimated_tooth_number'];
                final icdas = d['icdas_label_tr'] ?? d['severity_label_tr'];
                final pulp = d['pulp_proximity_percent'] ?? 0;
                final conf = (((d['confidence'] ?? 0.8) as num) * 100).round();
                return Container(
                  margin: const EdgeInsets.only(top: 6),
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: const Color(0xFF1E293B),
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Flexible(
                        child: Text(
                          'Diş #$tooth • $icdas\nPulpa Yakınlığı: %$pulp',
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 11,
                          ),
                        ),
                      ),
                      Text(
                        '%$conf Güven',
                        style: const TextStyle(
                          color: Colors.greenAccent,
                          fontWeight: FontWeight.bold,
                          fontSize: 11,
                        ),
                      ),
                    ],
                  ),
                );
              }),
            ],
          ],
        ],
      ),
    );
  }

  Widget _buildLayerChip(String key, String label) {
    final active = _activeImageLayer == key;
    return ChoiceChip(
      selected: active,
      label: Text(label, style: const TextStyle(fontSize: 11)),
      onSelected: (_) {
        setState(() {
          _activeImageLayer = key;
        });
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cariesList =
        (_clinicalContext?['active_caries_teeth'] as List?) ?? const [];
    final recentProcs =
        (_clinicalContext?['recent_procedures'] as List?) ?? const [];
    final allergy = _clinicalContext?['known_allergies'] as String?;

    return Scaffold(
      appBar: AppBar(
        title: const Text('AI Klinik Asistan & Radyoloji'),
        centerTitle: false,
      ),
      body: Column(
        children: [
          Expanded(
            child: ListView(
              padding: const EdgeInsets.all(16),
              children: [
                // Hasta Profil Hafıza Kartı
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: const Color(0xFF0F172A),
                    borderRadius: BorderRadius.circular(16),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        _loadingContext
                            ? 'Klinik profiliniz yükleniyor...'
                            : 'Merhaba, ${_clinicalContext?['full_name'] ?? 'Değerli Hastamız'}',
                        style: const TextStyle(
                          color: Colors.white,
                          fontSize: 18,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 6),
                      const Text(
                        'Odontogram bulgularınız, son işlemleriniz ve alerji kaydınızla kişiselleştirilmiş triyaj ve çürük tarama asistanı.',
                        style: TextStyle(color: Colors.white70, fontSize: 12),
                      ),
                      if (_clinicalContext != null) ...[
                        const Divider(color: Colors.white24, height: 20),
                        Wrap(
                          spacing: 8,
                          runSpacing: 6,
                          children: [
                            _buildMemoryBadge(
                              cariesList.isNotEmpty
                                  ? 'Aktif Çürük: ${cariesList.map((t) => '#$t').join(', ')}'
                                  : 'Aktif Çürük Kaydı Yok',
                              Colors.lightBlueAccent,
                            ),
                            if (recentProcs.isNotEmpty)
                              _buildMemoryBadge(
                                'Son İşlem: ${recentProcs.first}',
                                Colors.greenAccent,
                              ),
                            if (allergy != null && allergy.isNotEmpty)
                              _buildMemoryBadge(
                                'Alerji: $allergy',
                                Colors.amberAccent,
                              ),
                          ],
                        ),
                      ],
                    ],
                  ),
                ),
                const SizedBox(height: 14),

                // Mod Seçici (Muayene Öncesi / Sonrası)
                SegmentedButton<String>(
                  segments: const [
                    ButtonSegment(
                      value: 'PRE_VISIT',
                      icon: Icon(Icons.medical_services_outlined, size: 18),
                      label: Text('Muayene Öncesi'),
                    ),
                    ButtonSegment(
                      value: 'POST_VISIT',
                      icon: Icon(Icons.healing_outlined, size: 18),
                      label: Text('Muayene Sonrası'),
                    ),
                  ],
                  selected: {_mode},
                  onSelectionChanged: (selection) {
                    setState(() {
                      _mode = selection.first;
                    });
                  },
                ),
                const SizedBox(height: 12),

                if (_mode == 'PRE_VISIT') _buildMobileRadiologyCard(theme),

                // VAS Ağrı Şiddeti
                Row(
                  children: [
                    Text(
                      'Ağrı Şiddeti (VAS): ${_painScale.round()}/10',
                      style: theme.textTheme.bodySmall
                          ?.copyWith(fontWeight: FontWeight.bold),
                    ),
                    Expanded(
                      child: Slider(
                        value: _painScale,
                        min: 0,
                        max: 10,
                        divisions: 10,
                        label: '${_painScale.round()}',
                        onChanged: (v) => setState(() => _painScale = v),
                      ),
                    ),
                  ],
                ),

                // Hızlı Semptom Çipleri
                Wrap(
                  spacing: 8,
                  runSpacing: 6,
                  children: _mode == 'PRE_VISIT'
                      ? _preVisitChips.map((chip) {
                          final key = chip['key']!;
                          final selected = _selectedSymptoms.contains(key);
                          return FilterChip(
                            selected: selected,
                            label: Text(chip['label']!,
                                style: const TextStyle(fontSize: 12)),
                            onSelected: (val) {
                              setState(() {
                                if (val) {
                                  _selectedSymptoms.add(key);
                                  if (_messageController.text.trim().isEmpty) {
                                    _messageController.text = chip['prompt']!;
                                  }
                                } else {
                                  _selectedSymptoms.remove(key);
                                }
                              });
                            },
                          );
                        }).toList()
                      : _postVisitChips.map((chip) {
                          return ActionChip(
                            label: Text(chip['label']!,
                                style: const TextStyle(fontSize: 12)),
                            onPressed: () {
                              setState(() {
                                _messageController.text = chip['prompt']!;
                              });
                            },
                          );
                        }).toList(),
                ),
                const SizedBox(height: 16),

                // Sohbet Yanıtları
                ..._turns.map((turn) {
                  final isUser = turn['sender'] == 'user';
                  if (isUser) {
                    return Align(
                      alignment: Alignment.centerRight,
                      child: Container(
                        margin: const EdgeInsets.only(bottom: 12),
                        padding: const EdgeInsets.symmetric(
                            horizontal: 14, vertical: 10),
                        decoration: BoxDecoration(
                          color: theme.colorScheme.primary,
                          borderRadius: BorderRadius.circular(14),
                        ),
                        child: Text(
                          turn['text'] as String,
                          style: const TextStyle(
                              color: Colors.white, fontSize: 13),
                        ),
                      ),
                    );
                  }

                  final meta = turn['meta'] as Map<String, dynamic>?;
                  final checklist =
                      (meta?['action_checklist'] as List?) ?? const [];
                  final redFlags =
                      (meta?['red_flag_alerts'] as List?) ?? const [];

                  return Card(
                    margin: const EdgeInsets.only(bottom: 14),
                    child: Padding(
                      padding: const EdgeInsets.all(14),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          if (meta != null) ...[
                            Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                Flexible(
                                  child: Text(
                                    meta['triage_badge_tr']?.toString() ??
                                        'Klinik Değerlendirme',
                                    style: const TextStyle(
                                      fontWeight: FontWeight.bold,
                                      fontSize: 12,
                                    ),
                                  ),
                                ),
                                Text(
                                  'Skor: ${meta['urgency_score']}/100',
                                  style: TextStyle(
                                    fontWeight: FontWeight.bold,
                                    fontSize: 12,
                                    color: theme.colorScheme.primary,
                                  ),
                                ),
                              ],
                            ),
                            const Divider(height: 16),
                          ],
                          Text(
                            turn['text'] as String,
                            style: const TextStyle(fontSize: 13, height: 1.4),
                          ),
                          if (redFlags.isNotEmpty) ...[
                            const SizedBox(height: 10),
                            ...redFlags.map(
                              (f) => Padding(
                                padding: const EdgeInsets.only(bottom: 4),
                                child: Text(
                                  '⚠️ $f',
                                  style: const TextStyle(
                                    color: Colors.redAccent,
                                    fontSize: 12,
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                              ),
                            ),
                          ],
                          if (checklist.isNotEmpty) ...[
                            const SizedBox(height: 10),
                            ...checklist.map(
                              (step) => Padding(
                                padding: const EdgeInsets.only(bottom: 4),
                                child: Text(
                                  '✓ $step',
                                  style: const TextStyle(fontSize: 12),
                                ),
                              ),
                            ),
                          ],
                        ],
                      ),
                    ),
                  );
                }),
              ],
            ),
          ),

          // Alt Mesaj Gönderim Çubuğu
          SafeArea(
            top: false,
            child: Container(
              padding: const EdgeInsets.fromLTRB(12, 8, 12, 10),
              decoration: BoxDecoration(
                color: theme.colorScheme.surface,
                border: Border(top: BorderSide(color: Colors.grey.shade300)),
              ),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _messageController,
                      decoration: InputDecoration(
                        hintText: _mode == 'PRE_VISIT'
                            ? 'Şikayetinizi yazın...'
                            : 'Tedavi sonrası sorunuzu yazın...',
                        isDense: true,
                        border: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(12),
                        ),
                      ),
                      onSubmitted: (_) => _sendMessage(),
                    ),
                  ),
                  const SizedBox(width: 8),
                  FilledButton.icon(
                    onPressed: _sending ? null : _sendMessage,
                    icon: _sending
                        ? const SizedBox(
                            width: 16,
                            height: 16,
                            child: CircularProgressIndicator(
                                strokeWidth: 2, color: Colors.white),
                          )
                        : const Icon(Icons.send, size: 18),
                    label: const Text('Sor'),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildMemoryBadge(String label, Color color) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: color.withAlpha(36),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: color.withAlpha(102)),
      ),
      child: Text(
        label,
        style:
            TextStyle(color: color, fontSize: 11, fontWeight: FontWeight.w600),
      ),
    );
  }
}
