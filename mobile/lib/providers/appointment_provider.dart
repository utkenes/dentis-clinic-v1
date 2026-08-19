import 'package:flutter/material.dart';
import 'package:dio/dio.dart';
import '../core/network/api_client.dart';
import '../models/appointment_model.dart';

class AppointmentProvider extends ChangeNotifier {
  final ApiClient _apiClient = ApiClient();

  List<AppointmentModel> _appointments = [];
  bool _isLoading = false;
  String? _errorMessage;

  List<AppointmentModel> get appointments => _appointments;
  List<AppointmentModel> get upcomingAppointments =>
      _appointments.where((a) => a.isUpcoming).toList();
  List<AppointmentModel> get pastAppointments =>
      _appointments.where((a) => a.isPast).toList();
  List<AppointmentModel> get cancelledAppointments =>
      _appointments.where((a) => a.isCancelled).toList();

  bool get isLoading => _isLoading;
  String? get errorMessage => _errorMessage;

  Future<void> fetchMyAppointments() async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final response = await _apiClient.getMyAppointments();
      if (response.statusCode == 200) {
        final list = response.data as List<dynamic>;
        _appointments = list.map((e) => AppointmentModel.fromJson(e as Map<String, dynamic>)).toList();
      }
    } on DioException catch (e) {
      _errorMessage = e.response?.data['detail'] as String? ?? 'Randevular alınamadı.';
    } catch (e) {
      _errorMessage = 'Bir hata oluştu.';
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<bool> cancelAppointment(int appointmentId) async {
    try {
      final response = await _apiClient.cancelAppointment(appointmentId);
      if (response.statusCode == 200) {
        await fetchMyAppointments();
        return true;
      }
    } on DioException catch (e) {
      _errorMessage = e.response?.data['detail'] as String? ?? 'Randevu iptal edilemedi.';
    } catch (e) {
      _errorMessage = 'Bir hata oluştu.';
    }
    notifyListeners();
    return false;
  }
}
