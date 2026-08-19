import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:intl/intl.dart';
import '../../providers/appointment_provider.dart';
import '../../models/appointment_model.dart';
import '../../core/theme/app_theme.dart';
import '../../core/network/api_client.dart';
import '../../core/widgets/loading_indicator.dart';
import '../../core/widgets/error_view.dart';
import '../../core/widgets/status_badge.dart';
import '../../core/widgets/mobile_web_container.dart';

class AppointmentDetailScreen extends StatefulWidget {
  final int appointmentId;

  const AppointmentDetailScreen({super.key, required this.appointmentId});

  @override
  State<AppointmentDetailScreen> createState() => _AppointmentDetailScreenState();
}

class _AppointmentDetailScreenState extends State<AppointmentDetailScreen> {
  final ApiClient _apiClient = ApiClient();
  AppointmentModel? _appointment;
  bool _isLoading = true;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _fetchDetail();
  }

  Future<void> _fetchDetail() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final response = await _apiClient.getAppointmentDetail(widget.appointmentId);
      if (response.statusCode == 200) {
        setState(() {
          _appointment = AppointmentModel.fromJson(response.data as Map<String, dynamic>);
          _isLoading = false;
        });
      }
    } catch (e) {
      setState(() {
        _errorMessage = 'Randevu detayları yüklenemedi.';
        _isLoading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Randevu Detayı'),
      ),
      body: MobileWebContainer(
        child: _isLoading
            ? const LoadingIndicator(message: 'Detaylar yükleniyor...')
            : _errorMessage != null
                ? ErrorView(message: _errorMessage!, onRetry: _fetchDetail)
                : _buildDetailContent(),
      ),
    );
  }

  Widget _buildDetailContent() {
    final appt = _appointment!;

    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        appt.service?.name ?? 'Diş Muayenesi',
                        style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                      ),
                      StatusBadge(status: appt.status),
                    ],
                  ),
                  const Divider(height: 24),
                  _row('Doktor', 'Dr. ${appt.doctor?.fullName ?? 'Doktor'}'),
                  const Divider(height: 24),
                  _row('Uzmanlık', appt.doctor?.specialty ?? 'Genel'),
                  const Divider(height: 24),
                  _row('Tarih', DateFormat('dd MMMM yyyy, EEEE', 'tr_TR').format(appt.startDatetime)),
                  const Divider(height: 24),
                  _row('Başlangıç', DateFormat('HH:mm').format(appt.startDatetime)),
                  const Divider(height: 24),
                  _row('Bitiş', DateFormat('HH:mm').format(appt.endDatetime)),
                  if (appt.notes != null && appt.notes!.isNotEmpty) ...[
                    const Divider(height: 24),
                    _row('Notlar', appt.notes!),
                  ],
                  if (appt.cancelledAt != null) ...[
                    const Divider(height: 24),
                    _row('İptal Tarihi', DateFormat('dd MMMM yyyy HH:mm', 'tr_TR').format(appt.cancelledAt!)),
                  ],
                ],
              ),
            ),
          ),
          const SizedBox(height: 24),

          if (appt.isUpcoming) ...[
            ElevatedButton.icon(
              style: ElevatedButton.styleFrom(backgroundColor: AppTheme.errorColor),
              onPressed: _showCancelDialog,
              icon: const Icon(Icons.cancel_outlined),
              label: const Text('Randevuyu İptal Et'),
            ),
          ],
        ],
      ),
    );
  }

  Widget _row(String label, String val) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(label, style: const TextStyle(color: AppTheme.textSecondaryColor, fontSize: 14)),
        Text(val, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
      ],
    );
  }

  void _showCancelDialog() {
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Randevuyu İptal Et'),
        content: const Text('Bu randevuyu iptal etmek istediğinize emin misiniz?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Vazgeç'),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(backgroundColor: AppTheme.errorColor),
            onPressed: () async {
              Navigator.of(ctx).pop();
              final provider = Provider.of<AppointmentProvider>(context, listen: false);
              final ok = await provider.cancelAppointment(widget.appointmentId);
              if (mounted && ok) {
                _fetchDetail();
              }
            },
            child: const Text('İptal Et'),
          ),
        ],
      ),
    );
  }
}
