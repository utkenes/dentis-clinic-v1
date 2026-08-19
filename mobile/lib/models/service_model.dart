class ServiceModel {
  final int id;
  final int clinicId;
  final String name;
  final String? description;
  final int durationMinutes;
  final bool isActive;

  ServiceModel({
    required this.id,
    required this.clinicId,
    required this.name,
    this.description,
    required this.durationMinutes,
    required this.isActive,
  });

  factory ServiceModel.fromJson(Map<String, dynamic> json) {
    return ServiceModel(
      id: json['id'] as int,
      clinicId: json['clinic_id'] as int,
      name: json['name'] as String,
      description: json['description'] as String?,
      durationMinutes: json['duration_minutes'] as int,
      isActive: json['is_active'] as bool? ?? true,
    );
  }
}
