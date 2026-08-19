class DoctorModel {
  final int id;
  final int clinicId;
  final String firstName;
  final String lastName;
  final String specialty;
  final String? bio;
  final bool isActive;

  DoctorModel({
    required this.id,
    required this.clinicId,
    required this.firstName,
    required this.lastName,
    required this.specialty,
    this.bio,
    required this.isActive,
  });

  String get fullName => '$firstName $lastName';

  factory DoctorModel.fromJson(Map<String, dynamic> json) {
    return DoctorModel(
      id: json['id'] as int,
      clinicId: json['clinic_id'] as int,
      firstName: json['first_name'] as String,
      lastName: json['last_name'] as String,
      specialty: json['specialty'] as String,
      bio: json['bio'] as String?,
      isActive: json['is_active'] as bool? ?? true,
    );
  }
}
