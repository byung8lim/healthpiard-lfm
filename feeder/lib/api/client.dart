import 'dart:convert';
import 'package:http/http.dart' as http;
import '../config/runtime_config.dart';

class ApiClient {
  ApiClient({http.Client? client}) : _client = client ?? http.Client();
  final http.Client _client;
  Uri uri(String path) => Uri.parse('${RuntimeConfig.baseUrl}$path');
  Future<http.Response> get(String path, {Map<String, String>? headers}) => _client.get(uri(path), headers: headers);
  Future<http.Response> postJson(String path, Map<String, Object?> body, {Map<String, String>? headers}) =>
      _client.post(uri(path), headers: {'content-type': 'application/json', ...?headers}, body: jsonEncode(body));
}
