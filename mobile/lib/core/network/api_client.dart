import 'package:dio/dio.dart';
import '../config/app_config.dart';
import '../storage/token_storage.dart';

class ApiClient {
  late final Dio dio;

  ApiClient() {
    dio = Dio(
      BaseOptions(
        baseUrl: AppConfig.apiBaseUrl,
        connectTimeout: const Duration(seconds: 10),
        receiveTimeout: const Duration(seconds: 10),
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        },
      ),
    );

    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          final token = await TokenStorage.getToken();
          if (token != null && token.isNotEmpty) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          return handler.next(options);
        },
        onError: (DioException e, handler) async {
          // 401 Unauthorized handling
          if (e.response?.statusCode == 401) {
            await TokenStorage.clearAll();
          }

          // Connection fallback: 127.0.0.1 -> localhost
          if (e.type == DioExceptionType.connectionError || e.type == DioExceptionType.unknown) {
            if (dio.options.baseUrl.contains('127.0.0.1')) {
              dio.options.baseUrl = dio.options.baseUrl.replaceAll('127.0.0.1', 'localhost');
            } else if (dio.options.baseUrl.contains('localhost')) {
              dio.options.baseUrl = dio.options.baseUrl.replaceAll('localhost', '127.0.0.1');
            }
          }

          return handler.next(e);
        },
      ),
    );
  }

  // --- Auth Endpoints ---
  Future<Response> login(String email, String password) async {
    return await dio.post(
      '/auth/login',
      data: {'email': email, 'password': password},
    );
  }

  Future<Response> registerPatient({
    required String firstName,
    required String lastName,
    required String phone,
    required String email,
    required String password,
    int clinicId = AppConfig.defaultClinicId,
  }) async {
    return await dio.post(
      '/auth/register/patient',
      data: {
        'clinic_id': clinicId,
        'first_name': firstName,
        'last_name': lastName,
        'phone': phone,
        'email': email,
        'password': password,
      },
    );
  }

  Future<Response> getMe() async {
    return await dio.get('/auth/me');
  }

  // --- Public Clinic Endpoints ---
  Future<Response> getDoctors(int clinicId) async {
    return await dio.get('/clinics/$clinicId/doctors');
  }

  Future<Response> getServices(int clinicId) async {
    return await dio.get('/clinics/$clinicId/services');
  }

  Future<Response> getAvailability({
    required int clinicId,
    required int doctorId,
    required int serviceId,
    required String date,
  }) async {
    return await dio.get(
      '/clinics/$clinicId/availability',
      queryParameters: {
        'doctor_id': doctorId,
        'service_id': serviceId,
        'date': date,
      },
    );
  }

  // --- Appointment Endpoints ---
  Future<Response> createAppointment({
    required int clinicId,
    required int doctorId,
    required int serviceId,
    required String startDatetime,
    String? notes,
  }) async {
    return await dio.post(
      '/appointments',
      data: {
        'clinic_id': clinicId,
        'doctor_id': doctorId,
        'service_id': serviceId,
        'start_datetime': startDatetime,
        if (notes != null && notes.isNotEmpty) 'notes': notes,
      },
    );
  }

  Future<Response> getMyAppointments() async {
    return await dio.get('/appointments/me');
  }

  Future<Response> getAppointmentDetail(int appointmentId) async {
    return await dio.get('/appointments/$appointmentId');
  }

  Future<Response> cancelAppointment(int appointmentId) async {
    return await dio.post('/appointments/$appointmentId/cancel');
  }

  // --- Phase 21-24: AI Radiology Caries Scanner & Clinical Triage Assistant Endpoints ---
  Future<Response> getPatientAiClinicalContext() async {
    return await dio.get('/ai/patient/clinical-context');
  }

  Future<Response> getRadiologyPresets() async {
    return await dio.get('/ai/radiology/presets');
  }

  Future<Response> analyzePresetRadiograph(
    String presetId, {
    double sensitivity = 0.55,
  }) async {
    return await dio.post(
      '/ai/radiology/analyze-preset/$presetId',
      queryParameters: {'sensitivity': sensitivity},
    );
  }

  Future<Response> getRadiologyScanHistory() async {
    return await dio.get('/ai/radiology/scans');
  }

  Future<Response> askClinicalAssistant({
    required String mode,
    required String message,
    int painScale = 4,
    List<String> selectedSymptoms = const [],
    int? attachedCariesCount,
    String? attachedHighestSeverity,
  }) async {
    return await dio.post(
      '/ai/patient/assistant',
      data: {
        'mode': mode,
        'message': message,
        'pain_scale': painScale,
        'selected_symptoms': selectedSymptoms,
        if (attachedCariesCount != null)
          'attached_caries_count': attachedCariesCount,
        if (attachedHighestSeverity != null)
          'attached_highest_severity': attachedHighestSeverity,
      },
    );
  }
}
