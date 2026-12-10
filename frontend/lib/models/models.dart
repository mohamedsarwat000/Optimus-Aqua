class Farm {
  final String name;
  final String location;
  final double totalArea;
  final String soilType;
  final String specs;
  final String waterSourceType; // 'container' or 'pump'
  final double dailyWaterSupply;
  final double containerCurrentLevel;
  final String containerRefillPeriod; // 'day', 'week', 'month'

  Farm({
    required this.name,
    required this.location,
    required this.totalArea,
    required this.soilType,
    required this.specs,
    required this.waterSourceType,
    required this.dailyWaterSupply,
    required this.containerCurrentLevel,
    required this.containerRefillPeriod,
  });

  factory Farm.fromJson(Map<String, dynamic> json) => Farm(
        name: json['name'] ?? 'مزرعتي',
        location: json['location'] ?? '',
        totalArea: (json['total_area'] ?? 0).toDouble(),
        soilType: json['soil_type'] ?? '',
        specs: json['specs'] ?? '',
        waterSourceType: json['water_source_type'] ?? 'container',
        dailyWaterSupply: (json['daily_water_supply'] ?? 0).toDouble(),
        containerCurrentLevel: (json['container_current_level'] ?? 0).toDouble(),
        containerRefillPeriod: json['container_refill_period'] ?? 'day',
      );

  Map<String, dynamic> toJson() => {
        'name': name,
        'location': location,
        'total_area': totalArea,
        'soil_type': soilType,
        'specs': specs,
        'water_source_type': waterSourceType,
        'daily_water_supply': dailyWaterSupply,
        'container_current_level': containerCurrentLevel,
        'container_refill_period': containerRefillPeriod,
      };
}

class CropInfo {
  final String key;
  final String name;
  final int cycleDays;
  final double dailyWaterMm;
  final String idealTempC;
  final String soilMoistureNote;
  final String summary;

  CropInfo({
    required this.key,
    required this.name,
    required this.cycleDays,
    required this.dailyWaterMm,
    required this.idealTempC,
    required this.soilMoistureNote,
    required this.summary,
  });

  factory CropInfo.fromJson(Map<String, dynamic> json) => CropInfo(
        key: json['key'] ?? '',
        name: json['name'] ?? '',
        cycleDays: (json['cycle_days'] ?? 30) as int,
        dailyWaterMm: (json['daily_water_mm'] ?? 0).toDouble(),
        idealTempC: json['ideal_temp_c'] ?? '',
        soilMoistureNote: json['soil_moisture_note'] ?? '',
        summary: json['summary'] ?? '',
      );
}

class FieldItem {
  final int id;
  final String name;
  final String cropType;
  final double area;
  final String specs;

  FieldItem({
    required this.id,
    required this.name,
    required this.cropType,
    required this.area,
    required this.specs,
  });

  factory FieldItem.fromJson(Map<String, dynamic> json) => FieldItem(
        id: json['id'] as int,
        name: json['name'] ?? '',
        cropType: json['crop_type'] ?? '',
        area: (json['area'] ?? 0).toDouble(),
        specs: json['specs'] ?? '',
      );
}

class ReportItem {
  final int id;
  final int dayNumber;
  final String summary;
  final String waterPlanJson;
  final bool hasGap;
  final String createdAt;
  final String? calendarDate;
  final String nextDayInstruction;

  String get dayLabel => calendarDate ?? dayNumber.toString();

  ReportItem({
    required this.id,
    required this.dayNumber,
    required this.summary,
    required this.waterPlanJson,
    required this.hasGap,
    required this.createdAt,
    this.calendarDate,
    this.nextDayInstruction = '',
  });

  factory ReportItem.fromJson(Map<String, dynamic> json) => ReportItem(
        id: json['id'] as int,
        dayNumber: json['day_number'] as int,
        summary: json['summary'] ?? '',
        waterPlanJson: json['water_plan_json'] ?? '{}',
        hasGap: json['has_gap'] == true,
        createdAt: json['created_at'] ?? '',
        calendarDate: json['calendar_date'] as String?,
        nextDayInstruction: json['next_day_instruction'] ?? '',
      );
}

class AgentEvent {
  final String type;
  final String fromAgent;
  final String toAgent;
  final String message;
  final ReportItem? report;

  AgentEvent({
    required this.type,
    this.fromAgent = '',
    this.toAgent = '',
    this.message = '',
    this.report,
  });

  factory AgentEvent.fromJson(Map<String, dynamic> json) => AgentEvent(
        type: json['type'] ?? '',
        fromAgent: json['from_agent'] ?? '',
        toAgent: json['to_agent'] ?? '',
        message: json['message'] ?? '',
        report: json['report'] != null ? ReportItem.fromJson(json['report']) : null,
      );
}
