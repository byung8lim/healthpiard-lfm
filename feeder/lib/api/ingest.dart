import 'dart:convert';
import 'package:http/http.dart' as http;
import 'client.dart';

class IngestApi {
  IngestApi(this.client);
  final ApiClient client;
  Future<http.Response> uploadBytes(List<int> bytes, String mimeType, String idempotencyKey) => client.postJson(
    '/api/v1/ingests/items', {'content_base64': base64Encode(bytes), 'mime_type': mimeType, 'idempotency_key': idempotencyKey});
}
