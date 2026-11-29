import 'package:flutter/material.dart';
import 'api/client.dart';
import 'api/ingest.dart';
import 'api/applicability.dart';
import 'modes/collection_mode.dart';
import 'modes/test_mode.dart';

void main() => runApp(const FeederApp());
class FeederApp extends StatelessWidget {
  const FeederApp({super.key});
  @override Widget build(BuildContext context) {
    final client = ApiClient();
    return MaterialApp(home: DefaultTabController(length: 2, child: Scaffold(
      appBar: AppBar(title: const Text('Healthpiard Feeder'), bottom: const TabBar(tabs: [Tab(text: '수집'), Tab(text: '테스트 모드')])),
      body: TabBarView(children: [CollectionMode(api: IngestApi(client)), TestMode(api: ApplicabilityApi(client))]))));
  }
}
