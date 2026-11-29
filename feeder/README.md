# Healthpiard Feeder

Flutter 3.x scaffold for collection and field testing modes. Set `RuntimeConfig.baseUrl` to the API origin before use.

```sh
cd feeder
flutter pub get
flutter run
flutter test
```

The installation token is a random UUID stored by this app. The client does not read OS identifiers. Applicability is cached with ETag and refreshed hourly. Configure API authentication and the server's ingest contract for your deployment.
