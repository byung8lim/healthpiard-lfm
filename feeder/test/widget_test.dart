import 'package:flutter_test/flutter_test.dart';
import 'package:healthpiard_feeder/main.dart';

void main() {
  testWidgets('shows collection and test mode tabs', (tester) async {
    await tester.pumpWidget(const FeederApp());
    expect(find.text('수집'), findsOneWidget);
    expect(find.text('테스트 모드'), findsOneWidget);
  });
}
