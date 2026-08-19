import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:intl/intl.dart';
import '../../providers/booking_provider.dart';
import '../../providers/doctor_provider.dart';
import '../../providers/service_provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/widgets/loading_indicator.dart';
import '../../core/widgets/error_view.dart';
import '../../core/widgets/empty_state_view.dart';
import '../../core/widgets/mobile_web_container.dart';
import 'booking_success_screen.dart';

class BookingWizardScreen extends StatefulWidget {
  const BookingWizardScreen({super.key});

  @override
  State<BookingWizardScreen> createState() => _BookingWizardScreenState();
}

class _BookingWizardScreenState extends State<BookingWizardScreen> {
  final _notesController = TextEditingController();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final booking = Provider.of<BookingProvider>(context, listen: false);
      booking.resetWizard();
      Provider.of<ServiceProvider>(context, listen: false).fetchServices();
      Provider.of<DoctorProvider>(context, listen: false).fetchDoctors();
    });
  }

  @override
  void dispose() {
    _notesController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final booking = Provider.of<BookingProvider>(context);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Randevu Planlama'),
        leading: IconButton(
          icon: const Icon(Icons.close),
          onPressed: () {
            booking.resetWizard();
            Navigator.of(context).pop();
          },
        ),
      ),
      body: MobileWebContainer(
        child: Column(
          children: [
            // İlerleme Çubuğu (Stepper Indicator)
            _buildStepperHeader(booking.currentStep),

            Expanded(
              child: _buildStepContent(booking),
            ),

            // Alt Gezinme Butonları
            _buildBottomBar(booking),
          ],
        ),
      ),
    );
  }

  Widget _buildStepperHeader(int currentStep) {
    final steps = ['Hizmet', 'Doktor', 'Tarih', 'Saat', 'Onay'];
    return Container(
      color: Colors.white,
      padding: const EdgeInsets.symmetric(vertical: 12, horizontal: 16),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: List.generate(steps.length, (index) {
          final isActive = index == currentStep;
          final isCompleted = index < currentStep;

          return Row(
            children: [
              Container(
                width: 28,
                height: 28,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: isCompleted
                      ? AppTheme.successColor
                      : (isActive ? AppTheme.primaryColor : const Color(0xFFE2E8F0)),
                ),
                child: Center(
                  child: isCompleted
                      ? const Icon(Icons.check, size: 16, color: Colors.white)
                      : Text(
                          '${index + 1}',
                          style: TextStyle(
                            color: isActive || isCompleted ? Colors.white : AppTheme.textSecondaryColor,
                            fontWeight: FontWeight.bold,
                            fontSize: 12,
                          ),
                        ),
                ),
              ),
              if (index < steps.length - 1)
                Container(
                  width: 20,
                  height: 2,
                  margin: const EdgeInsets.symmetric(horizontal: 4),
                  color: isCompleted ? AppTheme.successColor : const Color(0xFFE2E8F0),
                ),
            ],
          );
        }),
      ),
    );
  }

  Widget _buildStepContent(BookingProvider booking) {
    switch (booking.currentStep) {
      case 0:
        return _buildStep1Services(booking);
      case 1:
        return _buildStep2Doctors(booking);
      case 2:
        return _buildStep3Date(booking);
      case 3:
        return _buildStep4Slots(booking);
      case 4:
        return _buildStep5Confirmation(booking);
      default:
        return Container();
    }
  }

  // STEP 1: HİZMET SEÇİMİ
  Widget _buildStep1Services(BookingProvider booking) {
    final serviceProvider = Provider.of<ServiceProvider>(context);
    if (serviceProvider.isLoading) return const LoadingIndicator(message: 'Hizmetler yükleniyor...');
    if (serviceProvider.errorMessage != null) {
      return ErrorView(message: serviceProvider.errorMessage!, onRetry: () => serviceProvider.fetchServices());
    }

    return ListView.builder(
      padding: const EdgeInsets.all(16),
      itemCount: serviceProvider.services.length,
      itemBuilder: (context, index) {
        final service = serviceProvider.services[index];
        final isSelected = booking.selectedService?.id == service.id;

        return Card(
          margin: const EdgeInsets.only(bottom: 12),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
            side: BorderSide(
              color: isSelected ? AppTheme.primaryColor : const Color(0xFFE2E8F0),
              width: isSelected ? 2 : 1,
            ),
          ),
          child: ListTile(
            contentPadding: const EdgeInsets.all(16),
            leading: CircleAvatar(
              backgroundColor: isSelected ? AppTheme.primaryColor : AppTheme.primaryColor.withValues(alpha: 0.1),
              child: Icon(
                Icons.medical_information_outlined,
                color: isSelected ? Colors.white : AppTheme.primaryColor,
              ),
            ),
            title: Text(service.name, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
            subtitle: Text('Ortalama ${service.durationMinutes} Dakika', style: const TextStyle(fontSize: 13)),
            trailing: isSelected ? const Icon(Icons.check_circle, color: AppTheme.primaryColor) : null,
            onTap: () => booking.selectService(service),
          ),
        );
      },
    );
  }

  // STEP 2: DOKTOR SEÇİMİ
  Widget _buildStep2Doctors(BookingProvider booking) {
    final doctorProvider = Provider.of<DoctorProvider>(context);
    if (doctorProvider.isLoading) return const LoadingIndicator(message: 'Doktorlar yükleniyor...');
    if (doctorProvider.errorMessage != null) {
      return ErrorView(message: doctorProvider.errorMessage!, onRetry: () => doctorProvider.fetchDoctors());
    }

    return ListView.builder(
      padding: const EdgeInsets.all(16),
      itemCount: doctorProvider.doctors.length,
      itemBuilder: (context, index) {
        final doctor = doctorProvider.doctors[index];
        final isSelected = booking.selectedDoctor?.id == doctor.id;

        return Card(
          margin: const EdgeInsets.only(bottom: 12),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
            side: BorderSide(
              color: isSelected ? AppTheme.primaryColor : const Color(0xFFE2E8F0),
              width: isSelected ? 2 : 1,
            ),
          ),
          child: ListTile(
            contentPadding: const EdgeInsets.all(16),
            leading: CircleAvatar(
              backgroundColor: isSelected ? AppTheme.primaryColor : AppTheme.primaryColor.withValues(alpha: 0.1),
              child: Text(
                doctor.firstName.isNotEmpty ? doctor.firstName[0] : 'D',
                style: TextStyle(
                  fontWeight: FontWeight.bold,
                  color: isSelected ? Colors.white : AppTheme.primaryColor,
                ),
              ),
            ),
            title: Text('Dr. ${doctor.fullName}', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
            subtitle: Text(doctor.specialty, style: const TextStyle(fontSize: 13)),
            trailing: isSelected ? const Icon(Icons.check_circle, color: AppTheme.primaryColor) : null,
            onTap: () => booking.selectDoctor(doctor),
          ),
        );
      },
    );
  }

  // STEP 3: TARİH SEÇİMİ
  Widget _buildStep3Date(BookingProvider booking) {
    return Padding(
      padding: const EdgeInsets.all(20.0),
      child: Column(
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(20.0),
              child: Column(
                children: [
                  const Icon(Icons.calendar_month, size: 56, color: AppTheme.primaryColor),
                  const SizedBox(height: 16),
                  const Text('Randevu Tarihi Seçin', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 8),
                  Text(
                    booking.selectedDate != null
                        ? DateFormat('dd MMMM yyyy, EEEE', 'tr_TR').format(booking.selectedDate!)
                        : 'Lütfen bir tarih belirleyin',
                    style: const TextStyle(fontSize: 15, color: AppTheme.primaryColor, fontWeight: FontWeight.w600),
                  ),
                  const SizedBox(height: 20),
                  ElevatedButton.icon(
                    onPressed: () async {
                      final now = DateTime.now();
                      final picked = await showDatePicker(
                        context: context,
                        initialDate: booking.selectedDate ?? now,
                        firstDate: now,
                        lastDate: now.add(const Duration(days: 90)),
                        locale: const Locale('tr', 'TR'),
                      );
                      if (picked != null) {
                        booking.selectDate(picked);
                      }
                    },
                    icon: const Icon(Icons.edit_calendar),
                    label: const Text('Tarih Seç'),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  // STEP 4: SAAT SEÇİMİ (CANLI UYGUNLUK SLOTLARI)
  Widget _buildStep4Slots(BookingProvider booking) {
    if (booking.isLoadingAvailability) {
      return const LoadingIndicator(message: 'Uygun saat dilimleri hesaplanıyor...');
    }

    if (booking.errorMessage != null && !booking.isConflictError) {
      return ErrorView(
        message: booking.errorMessage!,
        onRetry: () => booking.fetchAvailability(),
      );
    }

    final slots = booking.availability?.slots ?? [];
    if (slots.isEmpty) {
      return EmptyStateView(
        icon: Icons.event_busy_outlined,
        title: 'Uygun Saat Bulunamadı',
        description: 'Seçilen tarih ve doktor için randevu saati kalmamıştır. Lütfen farklı bir tarih seçiniz.',
        actionLabel: 'Tarihi Değiştir',
        onAction: () => booking.setStep(2),
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.all(16.0),
          child: Text(
            '${DateFormat('dd MMMM yyyy', 'tr_TR').format(booking.selectedDate!)} için Alınabilir Saatler (${slots.length} Slot)',
            style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15, color: AppTheme.textPrimaryColor),
          ),
        ),
        Expanded(
          child: GridView.builder(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
              crossAxisCount: 3,
              childAspectRatio: 2.2,
              crossAxisSpacing: 10,
              mainAxisSpacing: 10,
            ),
            itemCount: slots.length,
            itemBuilder: (context, index) {
              final slot = slots[index];
              final timeStr = DateFormat('HH:mm').format(slot.startDatetime);
              final isSelected = booking.selectedSlot?.startDatetime == slot.startDatetime;

              return InkWell(
                onTap: () => booking.selectSlot(slot),
                borderRadius: BorderRadius.circular(10),
                child: Container(
                  decoration: BoxDecoration(
                    color: isSelected ? AppTheme.primaryColor : Colors.white,
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(
                      color: isSelected ? AppTheme.primaryColor : const Color(0xFFCBD5E1),
                      width: isSelected ? 2 : 1,
                    ),
                  ),
                  child: Center(
                    child: Text(
                      timeStr,
                      style: TextStyle(
                        fontSize: 15,
                        fontWeight: FontWeight.bold,
                        color: isSelected ? Colors.white : AppTheme.textPrimaryColor,
                      ),
                    ),
                  ),
                ),
              );
            },
          ),
        ),
      ],
    );
  }

  // STEP 5: ONAY VE ÖZET
  Widget _buildStep5Confirmation(BookingProvider booking) {
    final startStr = booking.selectedSlot != null
        ? DateFormat('dd MMMM yyyy - HH:mm', 'tr_TR').format(booking.selectedSlot!.startDatetime)
        : '';

    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Text('Randevu Özeti', style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
          const SizedBox(height: 16),

          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                children: [
                  _summaryRow(Icons.medical_information_outlined, 'Hizmet', booking.selectedService?.name ?? ''),
                  const Divider(height: 20),
                  _summaryRow(Icons.badge_outlined, 'Doktor', 'Dr. ${booking.selectedDoctor?.fullName ?? ''}'),
                  const Divider(height: 20),
                  _summaryRow(Icons.event_outlined, 'Tarih & Saat', startStr),
                  const Divider(height: 20),
                  _summaryRow(Icons.timer_outlined, 'Süre', '${booking.selectedService?.durationMinutes ?? 30} Dakika'),
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),

          // Not Girişi
          TextField(
            controller: _notesController,
            maxLines: 2,
            decoration: const InputDecoration(
              labelText: 'Doktora Notunuz (İsteğe Bağlı)',
              hintText: 'Şikayetinizi kısaca belirtebilirsiniz...',
            ),
            onChanged: (val) => booking.setNotes(val),
          ),
        ],
      ),
    );
  }

  Widget _summaryRow(IconData icon, String label, String value) {
    return Row(
      children: [
        Icon(icon, color: AppTheme.primaryColor, size: 22),
        const SizedBox(width: 12),
        Text(label, style: const TextStyle(color: AppTheme.textSecondaryColor, fontSize: 14)),
        const Spacer(),
        Text(value, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
      ],
    );
  }

  Widget _buildBottomBar(BookingProvider booking) {
    final currentStep = booking.currentStep;

    bool canProceed = false;
    if (currentStep == 0) canProceed = booking.selectedService != null;
    if (currentStep == 1) canProceed = booking.selectedDoctor != null;
    if (currentStep == 2) canProceed = booking.selectedDate != null;
    if (currentStep == 3) canProceed = booking.selectedSlot != null;
    if (currentStep == 4) canProceed = true;

    return Container(
      padding: const EdgeInsets.all(16),
      color: Colors.white,
      child: Row(
        children: [
          if (currentStep > 0)
            Expanded(
              child: OutlinedButton(
                onPressed: () => booking.setStep(currentStep - 1),
                style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(48)),
                child: const Text('Geri'),
              ),
            ),
          if (currentStep > 0) const SizedBox(width: 12),
          Expanded(
            flex: 2,
            child: ElevatedButton(
              onPressed: canProceed
                  ? () async {
                      if (currentStep == 2) {
                        // Step 3'ten 4'e geçerken saatleri yükle
                        booking.setStep(3);
                        booking.fetchAvailability();
                      } else if (currentStep < 4) {
                        booking.setStep(currentStep + 1);
                      } else {
                        // STEP 5: ONAY
                        final success = await booking.confirmBooking();
                        if (!mounted) return;

                        if (success && booking.lastCreatedAppointment != null) {
                          Navigator.of(context).pushReplacement(
                            MaterialPageRoute(
                              builder: (_) => BookingSuccessScreen(appointment: booking.lastCreatedAppointment!),
                            ),
                          );
                        } else if (booking.isConflictError) {
                          // 409 Conflict Uyarısı
                          showDialog(
                            context: context,
                            builder: (ctx) => AlertDialog(
                              title: const Text('Randevu Saati Doldu'),
                              content: Text(booking.errorMessage ?? 'Bu saat başkası tarafından alındı.'),
                              actions: [
                                TextButton(
                                  onPressed: () {
                                    Navigator.of(ctx).pop();
                                    booking.setStep(3); // Saat seçimine geri dön
                                  },
                                  child: const Text('Başka Saat Seç'),
                                ),
                              ],
                            ),
                          );
                        }
                      }
                    }
                  : null,
              style: ElevatedButton.styleFrom(minimumSize: const Size.fromHeight(48)),
              child: booking.isSubmitting
                  ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2))
                  : Text(currentStep == 4 ? 'Randevuyu Onayla' : 'Devam Et'),
            ),
          ),
        ],
      ),
    );
  }
}
