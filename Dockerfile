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

# UTC for pgjdbc (Asia/Calcutta alias issue we hit locally doesn't matter here
# since the image is Linux, but explicit is better).
ENV JAVA_TOOL_OPTIONS="-Duser.timezone=UTC"

ENTRYPOINT ["java", "-jar", "/app/app.jar"]
