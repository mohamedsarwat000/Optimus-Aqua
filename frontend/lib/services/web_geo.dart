import 'dart:async';
import 'dart:js_interop';

import 'package:web/web.dart' as web;

Future<({double lat, double lon})> getBrowserLocation() {
  final completer = Completer<({double lat, double lon})>();
  final geo = web.window.navigator.geolocation;

  void onSuccess(web.GeolocationPosition pos) {
    if (!completer.isCompleted) {
      completer.complete((
        lat: pos.coords.latitude.toDouble(),
        lon: pos.coords.longitude.toDouble(),
      ));
    }
  }

  void onError(web.GeolocationPositionError err) {
    if (!completer.isCompleted) {
      completer.completeError(
        Exception('تعذر تحديد الموقع المباشر (${err.message}). تأكد من السماح بالوصول للموقع أو استخدم البحث اليدوي.'),
      );
    }
  }

  geo.getCurrentPosition(onSuccess.toJS, onError.toJS);
  return completer.future;
}
