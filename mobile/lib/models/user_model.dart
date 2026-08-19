class PatientProfileModel {
  final int id;
  final int clinicId;
  final int userId;
  final String firstName;
  final String lastName;
  final String phone;
  final String email;

  PatientProfileModel({
    required this.id,
    required this.clinicId,
    required this.userId,
    required this.firstName,
    required this.lastName,
    required this.phone,
    required this.email,
  });

  factory PatientProfileModel.fromJson(Map<String, dynamic> json) {
    return PatientProfileModel(
      id: json['id'] as int,
      clinicId: json['clinic_id'] as int,
      userId: json['user_id'] as int,
      firstName: json['first_name'] as String? ?? '',
      lastName: json['last_name'] as String? ?? '',
      phone: json['phone'] as String? ?? '',
      email: json['email'] as String? ?? '',
    );
  }
}

class UserModel {
  final int id;
  final int clinicId;
  final String email;
  final String role;
  final PatientProfileModel? patientProfile;

  UserModel({
    required this.id,
    required this.clinicId,
    required this.email,
    required this.role,
    this.patientProfile,
  });

  factory UserModel.fromJson(Map<String, dynamic> json) {
    return UserModel(
      id: json['id'] as int,
      clinicId: json['clinic_id'] as int,
      email: json['email'] as String,
      role: json['role'] as String,
      patientProfile: json['patient_profile'] != null
          ? PatientProfileModel.fromJson(json['patient_profile'] as Map<String, dynamic>)
          : null,
    );
  }
}
