class RuntimeConfig {
  static const String baseUrl = String.fromEnvironment('LFM_API_BASE_URL', defaultValue: 'http://localhost:8000');
  static const Duration applicabilityPollInterval = Duration(hours: 1);
}
