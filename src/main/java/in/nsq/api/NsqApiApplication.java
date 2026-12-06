//this file is responsible for the NsqApiApplication.
package in.nsq.api;
// The NsqApiApplication class is the entry point of the Spring Boot application. It contains the main method that starts the application and initializes the Spring context.
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication// @SpringBootApplication annotation is used to mark the main class of a Spring Boot application. It combines the functionality of @Configuration, @EnableAutoConfiguration, and @ComponentScan annotations, allowing the application to be configured and run with minimal setup.
public class NsqApiApplication {
    public static void main(String[] args) {
        SpringApplication.run(NsqApiApplication.class, args);
    }
}
