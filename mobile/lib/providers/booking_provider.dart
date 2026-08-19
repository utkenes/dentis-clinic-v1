import 'package:flutter/material.dart';
import 'package:dio/dio.dart';
import 'package:intl/intl.dart';
import '../core/network/api_client.dart';
import '../core/config/app_config.dart';
import '../models/doctor_model.dart';
import '../models/service_model.dart';
import '../models/availability_model.dart';
import '../models/appointment_model.dart';

class BookingProvider extends ChangeNotifier {
  final ApiClient _apiClient = ApiClient();

  int _currentStep = 0;

  ServiceModel? _selectedService;
  DoctorModel? _selectedDoctor;
  DateTime? _selectedDate;
  AvailabilityResponseModel? _availability;
  SlotInfoModel? _selectedSlot;
  String? _notes;

  bool _isLoadingAvailability = false;
  bool _isSubmitting = false;
  String? _errorMessage;
  bool _isConflictError = false;
  AppointmentModel? _lastCreatedAppointment;

  int get currentStep => _currentStep;
  ServiceModel? get selectedService => _selectedService;
  DoctorModel? get selectedDoctor => _selectedDoctor;
  DateTime? get selectedDate => _selectedDate;
  AvailabilityResponseModel? get availability => _availability;
  SlotInfoModel? get selectedSlot => _selectedSlot;
  String? get notes => _notes;

  bool get isLoadingAvailability => _isLoadingAvailability;
  bool get isSubmitting => _isSubmitting;
  String? get errorMessage => _errorMessage;
  bool get isConflictError => _isConflictError;
  AppointmentModel? get lastCreatedAppointment => _lastCreatedAppointment;

  void setStep(int step) {
    _currentStep = step;
    notifyListeners();
  }

  void selectService(ServiceModel service) {
    _selectedService = service;
    _availability = null;
    _selectedSlot = null;
    notifyListeners();
  }

  void selectDoctor(DoctorModel doctor) {
    _selectedDoctor = doctor;
    _availability = null;
    _selectedSlot = null;
    notifyListeners();
  }

  void selectDate(DateTime date) {
    _selectedDate = date;
    _availability = null;
    _selectedSlot = null;
    notifyListeners();
  }

  void selectSlot(SlotInfoModel slot) {
    _selectedSlot = slot;
    notifyListeners();
  }

  void setNotes(String? text) {
    _notes = text;
  }

  Future<void> fetchAvailability({int clinicId = AppConfig.defaultClinicId}) async {
    if (_selectedDoctor == null || _selectedService == null || _selectedDate == null) {
      return;
    }

    _isLoadingAvailability = true;
    _errorMessage = null;
    _selectedSlot = null;
    notifyListeners();

    final dateStr = DateFormat('yyyy-MM-dd').format(_selectedDate!);

    try {
      final response = await _apiClient.getAvailability(
        clinicId: clinicId,
        doctorId: _selectedDoctor!.id,
        serviceId: _selectedService!.id,
        date: dateStr,
      );

      if (response.statusCode == 200) {
        _availability = AvailabilityResponseModel.fromJson(response.data as Map<String, dynamic>);
      }
    } on DioException catch (e) {
      _errorMessage = e.response?.data['detail'] as String? ?? 'Uygun saatler alınamadı.';
    } catch (e) {
      _errorMessage = 'Bir hata oluştu.';
    } finally {
      _isLoadingAvailability = false;
      notifyListeners();
    }
  }

  Future<bool> confirmBooking({int clinicId = AppConfig.defaultClinicId}) async {
    if (_selectedDoctor == null || _selectedService == null || _selectedSlot == null) {
      _errorMessage = 'Lütfen tüm alanları doldurun.';
      notifyListeners();
      return false;
    }

    _isSubmitting = true;
    _errorMessage = null;
    _isConflictError = false;
    notifyListeners();

    try {
      final startIso = _selectedSlot!.startDatetime.toUtc().toIso8601String();
      final response = await _apiClient.createAppointment(
        clinicId: clinicId,
        doctorId: _selectedDoctor!.id,
        serviceId: _selectedService!.id,
        startDatetime: startIso,
        notes: _notes,
      );

      if (response.statusCode == 201) {
        _lastCreatedAppointment = AppointmentModel.fromJson(response.data as Map<String, dynamic>);
        _isSubmitting = false;
        notifyListeners();
        return true;
      }
    } on DioException catch (e) {
      if (e.response?.statusCode == 409) {
        // ÇAKIŞMA HATASI (409 Conflict)
        _isConflictError = true;
        _errorMessage = 'Bu randevu saati az önce başka bir hasta tarafından alındı. Lütfen başka bir saat seçin.';
        // Uygunluk saatlerini otomatik yenile
        await fetchAvailability(clinicId: clinicId);
      } else if (e.response != null && e.response?.data != null) {
        _errorMessage = e.response?.data['detail'] as String? ?? 'Randevu oluşturulamadı.';
      } else {
        _errorMessage = 'Sunucuya bağlanılamadı.';
      }
    } catch (e) {
      _errorMessage = 'Beklenmeyen bir hata oluştu.';
    }

    _isSubmitting = false;
    notifyListeners();
    return false;
  }

  void resetWizard() {
    _currentStep = 0;
    _selectedService = null;
    _selectedDoctor = null;
    _selectedDate = null;
    _availability = null;
    _selectedSlot = null;
    _notes = null;
    _isLoadingAvailability = false;
    _isSubmitting = false;
    _errorMessage = null;
    _isConflictError = false;
    _lastCreatedAppointment = null;
    notifyListeners();
  }
}
