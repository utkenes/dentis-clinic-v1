import 'package:flutter/material.dart';
import 'package:dio/dio.dart';
import '../core/network/api_client.dart';
import '../core/config/app_config.dart';
import '../models/doctor_model.dart';

class DoctorProvider extends ChangeNotifier {
  final ApiClient _apiClient = ApiClient();

  List<DoctorModel> _doctors = [];
  bool _isLoading = false;
  String? _errorMessage;

  List<DoctorModel> get doctors => _doctors;
  bool get isLoading => _isLoading;
  String? get errorMessage => _errorMessage;

  Future<void> fetchDoctors({int clinicId = AppConfig.defaultClinicId}) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final response = await _apiClient.getDoctors(clinicId);
      if (response.statusCode == 200) {
        final list = response.data as List<dynamic>;
        _doctors = list.map((e) => DoctorModel.fromJson(e as Map<String, dynamic>)).toList();
      }
    } on DioException catch (e) {
      _errorMessage = e.response?.data['detail'] as String? ?? 'Doktor listesi alınamadı.';
    } catch (e) {
      _errorMessage = 'Bir hata oluştu.';
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }
}
