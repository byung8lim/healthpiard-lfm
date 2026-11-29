import 'package:http/http.dart' as http;
import 'client.dart';

class ApplicabilityApi {
  ApplicabilityApi(this.client);
  final ApiClient client;
  String? _etag;
  DateTime? _checkedAt;
  Map<String, dynamic>? _cached;

  Future<Map<String, dynamic>> fetch({bool force = false}) async {
    if (!force && _cached != null && DateTime.now().difference(_checkedAt!) < const Duration(hours: 1)) return _cached!;
    final headers = _etag == null ? null : {'if-none-match': _etag!};
    final response = await client.get('/applicability', headers: headers);
    if (response.statusCode == 304 && _cached != null) { _checkedAt = DateTime.now(); return _cached!; }
    if (response.statusCode != 200) throw http.ClientException('Applicability check failed: ${response.statusCode}');
    _etag = response.headers['etag']; _checkedAt = DateTime.now();
    _cached = {'applicable': response.body.contains('"applicable":true'), 'body': response.body};
    return _cached!;
  }
}
