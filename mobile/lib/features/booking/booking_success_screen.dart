import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../../models/appointment_model.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/mobile_web_container.dart';
import '../home/main_navigation_screen.dart';

class BookingSuccessScreen extends StatelessWidget {
  final AppointmentModel appointment;

  const BookingSuccessScreen({super.key, required this.appointment});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: MobileWebContainer(
          child: Padding(
            padding: const EdgeInsets.all(24.0),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Container(
                  padding: const EdgeInsets.all(24),
                  decoration: const BoxDecoration(
                    color: Color(0xFFD1FAE5),
                    shape: BoxShape.circle,
                  ),
                  child: const Icon(Icons.check_circle, size: 72, color: AppTheme.successColor),
                ),
                const SizedBox(height: 24),
                const Text(
                  'Randevunuz Başarıyla Oluşturuldu!',
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    fontSize: 22,
                    fontWeight: FontWeight.bold,
                    color: AppTheme.textPrimaryColor,
                  ),
                ),
                const SizedBox(height: 8),
                const Text(
                  'Randevu detaylarınız aşağıdadır. İhtiyaç halinde Randevularım sayfasından takibini yapabilirsiniz.',
                  textAlign: TextAlign.center,
                  style: TextStyle(fontSize: 14, color: AppTheme.textSecondaryColor),
                ),
                const SizedBox(height: 32),

                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(20.0),
                    child: Column(
                      children: [
                        _detailRow('Hizmet', appointment.service?.name ?? 'Diş Muayenesi'),
                        const Divider(height: 20),
                        _detailRow('Doktor', 'Dr. ${appointment.doctor?.fullName ?? 'Doktor'}'),
                        const Divider(height: 20),
                        _detailRow(
                          'Tarih & Saat',
                          DateFormat('dd MMMM yyyy - HH:mm', 'tr_TR').format(appointment.startDatetime),
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 36),

                ElevatedButton(
                  onPressed: () {
                    Navigator.of(context).pushAndRemoveUntil(
                      MaterialPageRoute(builder: (_) => const MainNavigationScreen(initialIndex: 1)),
                      (route) => false,
                    );
                  },
                  child: const Text('Randevularımı Gör'),
                ),
                const SizedBox(height: 12),
                OutlinedButton(
                  onPressed: () {
                    Navigator.of(context).pushAndRemoveUntil(
                      MaterialPageRoute(builder: (_) => const MainNavigationScreen(initialIndex: 0)),
                      (route) => false,
                    );
                  },
                  style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(48)),
                  child: const Text('Ana Sayfaya Dön'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _detailRow(String label, String value) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(label, style: const TextStyle(color: AppTheme.textSecondaryColor, fontSize: 14)),
        Text(value, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
      ],
    );
  }
}
