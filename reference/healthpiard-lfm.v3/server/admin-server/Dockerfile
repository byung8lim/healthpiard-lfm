# syntax=docker/dockerfile:1
# React 19 frontend -> Spring Boot 3.5 Java 21 backend -> Java 21 runtime
FROM node:24-bookworm-slim AS frontend-build
WORKDIR /workspace/frontend
COPY frontend/package*.json ./
RUN npm install --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM maven:3.9-eclipse-temurin-21 AS backend-build
WORKDIR /workspace/backend
COPY backend/pom.xml ./
RUN mvn -B -q -DskipTests dependency:go-offline
COPY backend/src/ ./src/
COPY --from=frontend-build /workspace/frontend/dist/ ./src/main/resources/static/
RUN mvn -B -q test package

FROM eclipse-temurin:21-jre AS runtime
WORKDIR /app
RUN groupadd --system app && useradd --system --gid app --home /app app
COPY --from=backend-build --chown=app:app /workspace/backend/target/healthpiard-admin-0.10.0.jar /app/admin.jar
USER app
EXPOSE 8090
ENV ADMIN_PORT=8090 JAVA_TOOL_OPTIONS="-XX:MaxRAMPercentage=70.0 -Dfile.encoding=UTF-8"
ENTRYPOINT ["java","-jar","/app/admin.jar"]
