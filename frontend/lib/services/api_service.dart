import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import '../models/models.dart';

class ApiService {
  static const String _definedUrl = String.fromEnvironment('API_URL');

  static String get baseUrl {
    if (_definedUrl.isNotEmpty) return _definedUrl;
    final host = Uri.base.host;
    if (host.isNotEmpty) return 'http://$host:8000';
    return 'http://192.168.1.54:8000';
  }

  static Future<Farm> getFarm() async {
    final res = await http.get(Uri.parse('$baseUrl/farm'));
    _check(res);
    return Farm.fromJson(jsonDecode(res.body));
  }

  static Future<Farm> updateFarm(Farm farm) async {
    final res = await http.put(
      Uri.parse('$baseUrl/farm'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode(farm.toJson()),
    );
    _check(res);
    return Farm.fromJson(jsonDecode(res.body));
  }

  static Future<List<CropInfo>> getCrops() async {
    final res = await http.get(Uri.parse('$baseUrl/crops'));
    _check(res);
    final List data = jsonDecode(res.body);
    return data.map((e) => CropInfo.fromJson(e)).toList();
  }

  static Future<List<FieldItem>> getFields() async {
    final res = await http.get(Uri.parse('$baseUrl/fields'));
    _check(res);
    final List data = jsonDecode(res.body);
    return data.map((e) => FieldItem.fromJson(e)).toList();
  }

  static Future<FieldItem> createField({
    required String name,
    required String cropType,
    required double area,
    required String specs,
    String? plantingDate,
  }) async {
    final res = await http.post(
      Uri.parse('$baseUrl/fields'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'name': name,
        'crop_type': cropType,
        'area': area,
        'specs': specs,
        'planting_date': plantingDate,
      }),
    );
    _check(res);
    return FieldItem.fromJson(jsonDecode(res.body));
  }

  static Future<FieldItem> updateField({
    required int id,
    required String name,
    required String cropType,
    required double area,
    required String specs,
    String? plantingDate,
  }) async {
    final res = await http.put(
      Uri.parse('$baseUrl/fields/$id'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'name': name,
        'crop_type': cropType,
        'area': area,
        'specs': specs,
        'planting_date': plantingDate,
      }),
    );
    _check(res);
    return FieldItem.fromJson(jsonDecode(res.body));
  }

  static Future<void> deleteField(int id) async {
    final res = await http.delete(Uri.parse('$baseUrl/fields/$id'));
    _check(res);
  }

  static Future<List<ReportItem>> getReports({int? dayNumber}) async {
    final uri = dayNumber != null
        ? Uri.parse('$baseUrl/reports?day_number=$dayNumber')
        : Uri.parse('$baseUrl/reports');
    final res = await http.get(uri);
    _check(res);
    final List data = jsonDecode(res.body);
    return data.map((e) => ReportItem.fromJson(e)).toList();
  }

  static Future<String> sendChat(
    String message, {
    int? dayNumber,
    String? image,
    List<Map<String, String>> history = const [],
  }) async {
    final res = await http.post(
      Uri.parse('$baseUrl/chat'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'message': message,
        'day_number': dayNumber,
        if (image != null) 'image': image,
        if (history.isNotEmpty) 'history': history,
      }),
    );
    _check(res);
    return (jsonDecode(res.body)['reply'] ?? '') as String;
  }

  static Stream<AgentEvent> runSimulation(int dayNumber) async* {
    final client = http.Client();
    try {
      final request = http.Request('POST', Uri.parse('$baseUrl/simulation/run'))
        ..followRedirects = false
        ..headers['Content-Type'] = 'application/json'
        ..body = jsonEncode({
          'day_number': dayNumber,
        });

      final response = await client.send(request);
      if (response.statusCode < 200 || response.statusCode >= 300) {
        throw Exception('فشل تشغيل المحاكاة (${response.statusCode})');
      }

      final lines = response.stream.transform(utf8.decoder).transform(const LineSplitter());
      await for (final line in lines) {
        if (!line.startsWith('data: ')) continue;
        final payload = line.substring(6).trim();
        if (payload.isEmpty) continue;
        yield AgentEvent.fromJson(jsonDecode(payload));
      }
    } finally {
      client.close();
    }
  }

  static Future<List<Map<String, String>>> searchLocation(String query) async {
    final uri = Uri.parse('$baseUrl/location/search').replace(queryParameters: {'q': query});
    final res = await http.get(uri);
    _check(res);
    final List data = jsonDecode(res.body);
    return data
        .map((e) => {
              'display_name': (e['display_name'] ?? '').toString(),
              'lat': (e['lat'] ?? '').toString(),
              'lon': (e['lon'] ?? '').toString(),
            })
        .toList();
  }

  static Future<String> reverseLocation(double lat, double lon) async {
    final uri = Uri.parse('$baseUrl/location/reverse')
        .replace(queryParameters: {'lat': lat.toString(), 'lon': lon.toString()});
    final res = await http.get(uri);
    _check(res);
    return (jsonDecode(res.body)['display_name'] ?? '').toString();
  }

  static Future<void> resetHistory() async {
    final res = await http.post(
      Uri.parse('$baseUrl/simulation/reset'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'confirmed': true}),
    );
    _check(res);
  }

  static Future<List<TriageScenario>> getTriage({int? available}) async {
    final uri = Uri.parse('$baseUrl/demo/triage').replace(
      queryParameters: available == null ? null : {'available': '$available'},
    );
    final res = await http.get(uri);
    _check(res);
    final decoded = jsonDecode(res.body);
    if (decoded is Map<String, dynamic>) {
      return [TriageScenario.fromJson(decoded)];
    }
    if (decoded is List) {
      return decoded.whereType<Map<String, dynamic>>().map(TriageScenario.fromJson).toList();
    }
    throw const FormatException('تعذر قراءة بيانات المقارنة.');
  }

  static void _check(http.Response res) {
    if (res.statusCode < 200 || res.statusCode >= 300) {
      throw Exception('فشل الطلب (${res.statusCode}): ${res.body}');
    }
  }
}
