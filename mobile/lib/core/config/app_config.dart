class AppConfig {
  // Backend API Base URL
  static const String apiBaseUrl = 'http://127.0.0.1:8000/api/v1';

  // Varsayılan Klinik Yapılandırması (Bal Dental)
  static const int defaultClinicId = 1;
  static const String defaultClinicSlug = 'bal-dental';
  static const String defaultClinicName = 'Bal Dental Clinic';

  // Slot Adımı
  static const int slotIntervalMinutes = 15;
}
