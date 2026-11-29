import 'package:flutter/material.dart';
import '../api/applicability.dart';
import '../api/client.dart';

class TestMode extends StatefulWidget {
  const TestMode({super.key, required this.api});
  final ApplicabilityApi api;
  @override State<TestMode> createState() => _TestModeState();
}
class _TestModeState extends State<TestMode> {
  String message = '테스트 가능 여부를 확인하세요';
  Future<void> check() async {
    final result = await widget.api.fetch(force: true);
    setState(() => message = result['applicable'] == true ? '테스트 가능' : '이 기기 사용 제한');
  }
  @override Widget build(BuildContext context) => Center(child: Column(mainAxisSize: MainAxisSize.min, children: [Text(message), ElevatedButton(onPressed: check, child: const Text('추론 결과 제출 전 확인'))]));
}
