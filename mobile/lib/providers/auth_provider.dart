import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:dio/dio.dart';
import '../core/network/api_client.dart';
import '../core/storage/token_storage.dart';
import '../models/user_model.dart';

class AuthProvider extends ChangeNotifier {
  final ApiClient _apiClient = ApiClient();

  UserModel? _currentUser;
  bool _isLoading = false;
  bool _isCheckingSession = true;
  String? _errorMessage;

  UserModel? get currentUser => _currentUser;
  bool get isAuthenticated => _currentUser != null;
  bool get isLoading => _isLoading;
  bool get isCheckingSession => _isCheckingSession;
  String? get errorMessage => _errorMessage;

  Future<void> checkSession() async {
    _isCheckingSession = true;
    notifyListeners();

    try {
      final token = await TokenStorage.getToken();
      if (token != null && token.isNotEmpty) {
        final response = await _apiClient.getMe();
        if (response.statusCode == 200) {
          _currentUser = UserModel.fromJson(response.data as Map<String, dynamic>);
        } else {
          await TokenStorage.clearAll();
          _currentUser = null;
        }
      } else {
        _currentUser = null;
      }
    } catch (e) {
      await TokenStorage.clearAll();
      _currentUser = null;
    } finally {
      _isCheckingSession = false;
      notifyListeners();
    }
  }

  Future<bool> login(String email, String password) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final response = await _apiClient.login(email, password);
      if (response.statusCode == 200) {
        final token = response.data['access_token'] as String;
        await TokenStorage.saveToken(token);

        // Kullanıcı detaylarını çek
        final meResponse = await _apiClient.getMe();
        _currentUser = UserModel.fromJson(meResponse.data as Map<String, dynamic>);
        await TokenStorage.saveUserData(jsonEncode(meResponse.data));

        _isLoading = false;
        notifyListeners();
        return true;
      }
    } on DioException catch (e) {
      if (e.response != null && e.response?.data != null) {
        _errorMessage = e.response?.data['detail'] as String? ?? 'Giriş yapılamadı.';
      } else {
        _errorMessage = 'Sunucuya bağlanılamadı. Lütfen internet bağlantınızı kontrol edin.';
      }
    } catch (e) {
      _errorMessage = 'Beklenmeyen bir hata oluştu.';
    }

    _isLoading = false;
    notifyListeners();
    return false;
  }

  Future<bool> registerPatient({
    required String firstName,
    required String lastName,
    required String phone,
    required String email,
    required String password,
  }) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final response = await _apiClient.registerPatient(
        firstName: firstName,
        lastName: lastName,
        phone: phone,
        email: email,
        password: password,
      );

      if (response.statusCode == 201) {
        // Kayıt başarılı -> Doğrudan giriş yap
        final loginSuccess = await login(email, password);
        return loginSuccess;
      }
    } on DioException catch (e) {
      if (e.response != null && e.response?.data != null) {
        _errorMessage = e.response?.data['detail'] as String? ?? 'Kayıt olunamadı.';
      } else {
        _errorMessage = 'Sunucuya bağlanılamadı.';
      }
    } catch (e) {
      _errorMessage = 'Beklenmeyen bir hata oluştu.';
    }

    _isLoading = false;
    notifyListeners();
    return false;
  }

  Future<void> logout() async {
    await TokenStorage.clearAll();
    _currentUser = null;
    notifyListeners();
  }
}
