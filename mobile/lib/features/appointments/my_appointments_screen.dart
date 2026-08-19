import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:intl/intl.dart';
import '../../providers/appointment_provider.dart';
import '../../models/appointment_model.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/loading_indicator.dart';
import '../../core/widgets/error_view.dart';
import '../../core/widgets/empty_state_view.dart';
import '../../core/widgets/status_badge.dart';
import 'appointment_detail_screen.dart';

class MyAppointmentsScreen extends StatefulWidget {
  const MyAppointmentsScreen({super.key});

  @override
  State<MyAppointmentsScreen> createState() => _MyAppointmentsScreenState();
}

class _MyAppointmentsScreenState extends State<MyAppointmentsScreen> with SingleTickerProviderStateMixin {
  late TabController _tabController;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 3, vsync: this);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      Provider.of<AppointmentProvider>(context, listen: false).fetchMyAppointments();
    });
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final apptProvider = Provider.of<AppointmentProvider>(context);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Randevularım'),
        bottom: TabBar(
          controller: _tabController,
          labelColor: AppTheme.primaryColor,
          unselectedLabelColor: AppTheme.textSecondaryColor,
          indicatorColor: AppTheme.primaryColor,
          tabs: const [
            Tab(text: 'Yaklaşan'),
            Tab(text: 'Geçmiş'),
            Tab(text: 'İptal Edilen'),
          ],
        ),
      ),
      body: apptProvider.isLoading
          ? const LoadingIndicator(message: 'Randevularınız yükleniyor...')
          : apptProvider.errorMessage != null
              ? ErrorView(
                  message: apptProvider.errorMessage!,
                  onRetry: () => apptProvider.fetchMyAppointments(),
                )
              : TabBarView(
                  controller: _tabController,
                  children: [
                    _buildAppointmentList(apptProvider.upcomingAppointments, apptProvider, 'Yaklaşan randevunuz bulunmamaktadır.'),
                    _buildAppointmentList(apptProvider.pastAppointments, apptProvider, 'Geçmiş randevunuz bulunmamaktadır.'),
                    _buildAppointmentList(apptProvider.cancelledAppointments, apptProvider, 'İptal edilen randevunuz bulunmamaktadır.'),
                  ],
                ),
    );
  }

  Widget _buildAppointmentList(List<AppointmentModel> list, AppointmentProvider provider, String emptyMsg) {
    if (list.isEmpty) {
      return EmptyStateView(
        icon: Icons.event_note_outlined,
        title: 'Randevu Yok',
        description: emptyMsg,
      );
    }

    return RefreshIndicator(
      onRefresh: () => provider.fetchMyAppointments(),
      child: ListView.builder(
        padding: const EdgeInsets.all(16),
        itemCount: list.length,
        itemBuilder: (context, index) {
          final appt = list[index];
          return Card(
            margin: const EdgeInsets.only(bottom: 12),
            child: InkWell(
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute(builder: (_) => AppointmentDetailScreen(appointmentId: appt.id)),
                );
              },
              borderRadius: BorderRadius.circular(16),
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          appt.service?.name ?? 'Diş Muayenesi',
                          style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                        ),
                        StatusBadge(status: appt.status),
                      ],
                    ),
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        const Icon(Icons.badge_outlined, size: 16, color: AppTheme.primaryColor),
                        const SizedBox(width: 6),
                        Text(
                          'Dr. ${appt.doctor?.fullName ?? 'Doktor'}',
                          style: const TextStyle(fontSize: 14, color: AppTheme.textSecondaryColor),
                        ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Row(
                      children: [
                        const Icon(Icons.access_time, size: 16, color: AppTheme.primaryColor),
                        const SizedBox(width: 6),
                        Text(
                          DateFormat('dd MMMM yyyy - HH:mm', 'tr_TR').format(appt.startDatetime),
                          style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
                        ),
                      ],
                    ),

                    if (appt.isUpcoming) ...[
                      const Divider(height: 20),
                      Align(
                        alignment: Alignment.centerRight,
                        child: TextButton.icon(
                          onPressed: () => _confirmCancel(context, provider, appt.id),
                          icon: const Icon(Icons.cancel_outlined, color: AppTheme.errorColor, size: 18),
                          label: const Text('Randevuyu İptal Et', style: TextStyle(color: AppTheme.errorColor, fontSize: 13)),
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ),
          );
        },
      ),
    );
  }

  void _confirmCancel(BuildContext context, AppointmentProvider provider, int appointmentId) {
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Randevuyu İptal Et'),
        content: const Text('Bu randevuyu iptal etmek istediğinize emin misiniz? Bu işlem geri alınamaz.'),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Vazgeç'),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(backgroundColor: AppTheme.errorColor),
            onPressed: () async {
              Navigator.of(ctx).pop();
              final ok = await provider.cancelAppointment(appointmentId);
              if (mounted && ok) {
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('Randevunuz başarıyla iptal edildi.')),
                );
              }
            },
            child: const Text('İptal Et'),
          ),
        ],
      ),
    );
  }
}
