# syntax=docker/dockerfile:1

# ---- Build stage: compile to a jar inside a throwaway JDK image. ----
FROM eclipse-temurin:21-jdk-jammy AS build
WORKDIR /app

# Copy Maven wrapper + pom first for better layer caching: dependencies change
# far less often than source code.
COPY .mvn/ .mvn/
COPY mvnw pom.xml ./
RUN chmod +x mvnw && ./mvnw -B -q dependency:go-offline

# Source + package.
COPY src/ src/
RUN ./mvnw -B -q -DskipTests package

# ---- Runtime stage: slim JRE, no build tools. ----
FROM eclipse-temurin:21-jre-jammy
WORKDIR /app

# Non-root user for the running process.
RUN useradd --system --no-create-home --uid 1001 nsq
USER nsq

COPY --from=build /app/target/*.jar app.jar

EXPOSE 8080

# JVM tuning for Render's free tier (512MB RAM, slow shared CPU):
#   -XX:+UseSerialGC   — faster warmup than G1 in small containers
#   -Xss512k           — smaller thread stacks (default is 1MB)
#   -XX:MaxRAMPercentage=75  — cap heap at 75% of container memory
#   -Duser.timezone=UTC      — pgjdbc expects a canonical TZ (not Asia/Calcutta alias)
ENV JAVA_TOOL_OPTIONS="-XX:+UseSerialGC -Xss512k -XX:MaxRAMPercentage=75 -Duser.timezone=UTC"

ENTRYPOINT ["java", "-jar", "/app/app.jar"]
