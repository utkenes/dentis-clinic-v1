import 'package:flutter/material.dart';
import 'package:dio/dio.dart';
import '../core/network/api_client.dart';
import '../core/config/app_config.dart';
import '../models/service_model.dart';

class ServiceProvider extends ChangeNotifier {
  final ApiClient _apiClient = ApiClient();

  List<ServiceModel> _services = [];
  bool _isLoading = false;
  String? _errorMessage;

  List<ServiceModel> get services => _services;
  bool get isLoading => _isLoading;
  String? get errorMessage => _errorMessage;

  Future<void> fetchServices({int clinicId = AppConfig.defaultClinicId}) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final response = await _apiClient.getServices(clinicId);
      if (response.statusCode == 200) {
        final list = response.data as List<dynamic>;
        _services = list.map((e) => ServiceModel.fromJson(e as Map<String, dynamic>)).toList();
      }
    } on DioException catch (e) {
      _errorMessage = e.response?.data['detail'] as String? ?? 'Hizmet listesi alınamadı.';
    } catch (e) {
      _errorMessage = 'Bir hata oluştu.';
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }
}
