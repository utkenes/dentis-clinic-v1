class SlotInfoModel {
  final DateTime startDatetime;
  final DateTime endDatetime;

  SlotInfoModel({
    required this.startDatetime,
    required this.endDatetime,
  });

  factory SlotInfoModel.fromJson(Map<String, dynamic> json) {
    return SlotInfoModel(
      startDatetime: DateTime.parse(json['start_datetime'] as String),
      endDatetime: DateTime.parse(json['end_datetime'] as String),
    );
  }
}

class AvailabilityResponseModel {
  final String date;
  final int clinicId;
  final int doctorId;
  final int serviceId;
  final int durationMinutes;
  final List<SlotInfoModel> slots;

  AvailabilityResponseModel({
    required this.date,
    required this.clinicId,
    required this.doctorId,
    required this.serviceId,
    required this.durationMinutes,
    required this.slots,
  });

  factory AvailabilityResponseModel.fromJson(Map<String, dynamic> json) {
    var rawSlots = json['slots'] as List<dynamic>? ?? [];
    List<SlotInfoModel> parsedSlots = rawSlots
        .map((s) => SlotInfoModel.fromJson(s as Map<String, dynamic>))
        .toList();

    return AvailabilityResponseModel(
      date: json['date'] as String,
      clinicId: json['clinic_id'] as int,
      doctorId: json['doctor_id'] as int,
      serviceId: json['service_id'] as int,
      durationMinutes: json['duration_minutes'] as int,
      slots: parsedSlots,
    );
  }
}
