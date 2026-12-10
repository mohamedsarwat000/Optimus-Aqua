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
  final String? irrigationMethod;
  final double? pumpAvailableHours;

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
    this.irrigationMethod,
    this.pumpAvailableHours,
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
        irrigationMethod: json['irrigation_method'],
        pumpAvailableHours: (json['pump_available_hours'] as num?)?.toDouble(),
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
        'irrigation_method': irrigationMethod,
        'pump_available_hours': pumpAvailableHours,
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
  final String? plantingDate;

  FieldItem({
    required this.id,
    required this.name,
    required this.cropType,
    required this.area,
    required this.specs,
    this.plantingDate,
  });

  factory FieldItem.fromJson(Map<String, dynamic> json) => FieldItem(
        id: json['id'] as int,
        name: json['name'] ?? '',
        cropType: json['crop_type'] ?? '',
        area: (json['area'] ?? 0).toDouble(),
        specs: json['specs'] ?? '',
        plantingDate: json['planting_date'] as String?,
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

class TriageScenario {
  final String label;
  final int availableLiters;
  final int caseNumber;
  final int totalNeed;
  final int totalMin;
  final List<TriageField> fields;
  final String summaryAr;

  const TriageScenario({
    required this.label,
    required this.availableLiters,
    required this.caseNumber,
    required this.totalNeed,
    required this.totalMin,
    required this.fields,
    required this.summaryAr,
  });

  factory TriageScenario.fromJson(Map<String, dynamic> json) {
    final fields = json['fields'];
    return TriageScenario(
      label: _triageText(json['label']),
      availableLiters: _triageNumber(json['available_liters']).toInt(),
      caseNumber: _triageNumber(json['case']).toInt(),
      totalNeed: _triageNumber(json['total_need']).toInt(),
      totalMin: _triageNumber(json['total_min']).toInt(),
      fields: fields is List
          ? fields.whereType<Map<String, dynamic>>().map(TriageField.fromJson).toList()
          : const [],
      summaryAr: _triageText(json['summary_ar']),
    );
  }
}

class TriageField {
  final int id;
  final String name;
  final int need;
  final TriageResult normal;
  final TriageResult smart;
  final String reasonAr;

  const TriageField({
    required this.id,
    required this.name,
    required this.need,
    required this.normal,
    required this.smart,
    required this.reasonAr,
  });

  factory TriageField.fromJson(Map<String, dynamic> json) => TriageField(
        id: _triageNumber(json['id']).toInt(),
        name: _triageText(json['name']),
        need: _triageNumber(json['need']).toInt(),
        normal: TriageResult.fromJson(_triageObject(json['normal'])),
        smart: TriageResult.fromJson(_triageObject(json['smart'])),
        reasonAr: _triageText(json['reason_ar']),
      );
}

class TriageResult {
  final int liters;
  final double pct;
  final bool belowMin;
  final bool deferred;
  final bool partial;

  const TriageResult({
    required this.liters,
    required this.pct,
    required this.belowMin,
    required this.deferred,
    required this.partial,
  });

  factory TriageResult.fromJson(Map<String, dynamic> json) => TriageResult(
        liters: _triageNumber(json['liters']).toInt(),
        pct: _triageNumber(json['pct']).toDouble(),
        belowMin: json['below_min'] == true,
        deferred: json['deferred'] == true,
        partial: json['partial'] == true,
      );
}

num _triageNumber(Object? value) => value is num && value.isFinite ? value : 0;

String _triageText(Object? value) => value is String ? value : '';

Map<String, dynamic> _triageObject(Object? value) => value is Map<String, dynamic> ? value : const {};
