import 'doctor_model.dart';
import 'service_model.dart';

class AppointmentModel {
  final int id;
  final int clinicId;
  final int patientId;
  final int doctorId;
  final int serviceId;
  final DateTime startDatetime;
  final DateTime endDatetime;
  final String status;
  final String? notes;
  final DateTime? cancelledAt;
  final DateTime createdAt;
  final DoctorModel? doctor;
  final ServiceModel? service;

  AppointmentModel({
    required this.id,
    required this.clinicId,
    required this.patientId,
    required this.doctorId,
    required this.serviceId,
    required this.startDatetime,
    required this.endDatetime,
    required this.status,
    this.notes,
    this.cancelledAt,
    required this.createdAt,
    this.doctor,
    this.service,
  });

  bool get isCancelled => status.toUpperCase() == 'CANCELLED';
  bool get isUpcoming => !isCancelled && startDatetime.isAfter(DateTime.now());
  bool get isPast => !isCancelled && !isUpcoming;

  factory AppointmentModel.fromJson(Map<String, dynamic> json) {
    return AppointmentModel(
      id: json['id'] as int,
      clinicId: json['clinic_id'] as int,
      patientId: json['patient_id'] as int,
      doctorId: json['doctor_id'] as int,
      serviceId: json['service_id'] as int,
      startDatetime: DateTime.parse(json['start_datetime'] as String),
      endDatetime: DateTime.parse(json['end_datetime'] as String),
      status: json['status'] as String,
      notes: json['notes'] as String?,
      cancelledAt: json['cancelled_at'] != null
          ? DateTime.parse(json['cancelled_at'] as String)
          : null,
      createdAt: DateTime.parse(json['created_at'] as String),
      doctor: json['doctor'] != null
          ? DoctorModel.fromJson(json['doctor'] as Map<String, dynamic>)
          : null,
      service: json['service'] != null
          ? ServiceModel.fromJson(json['service'] as Map<String, dynamic>)
          : null,
    );
  }
}
