import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import '../api/ingest.dart';
import 'package:uuid/uuid.dart';

class CollectionMode extends StatelessWidget {
  const CollectionMode({super.key, required this.api});
  final IngestApi api;
  @override Widget build(BuildContext context) => Center(child: ElevatedButton(
    onPressed: () async { final file = await ImagePicker().pickImage(source: ImageSource.gallery); if (file != null) await api.uploadBytes(await file.readAsBytes(), 'image/jpeg', const Uuid().v4()); },
    child: const Text('이미지 수집')));
}
