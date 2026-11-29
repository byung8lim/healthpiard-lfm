import 'package:shared_preferences/shared_preferences.dart';
import 'package:uuid/uuid.dart';

class InstallationToken {
  static const _key = 'installation_token_v1';
  static Future<String> getOrCreate() async {
    final prefs = await SharedPreferences.getInstance();
    final current = prefs.getString(_key);
    if (current != null) return current;
    final token = const Uuid().v4();
    await prefs.setString(_key, token);
    return token;
  }
}
