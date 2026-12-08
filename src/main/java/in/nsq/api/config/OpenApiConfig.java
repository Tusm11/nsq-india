package in.nsq.api.config;

import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.info.Contact;
import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.info.License;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class OpenApiConfig {

    @Bean
    public OpenAPI nsqIndiaOpenAPI() {
        return new OpenAPI()
            .info(new Info()
                .title("NSQ India API")
                .version("v1")
                .description(
                    "Open API for India's drug quality (NSQ) alerts, aggregated from CDSCO publications.\n\n" +
                    "**3,080 alerts**, March 2013 - June 2025. Filter by year, state, product, " +
                    "manufacturer, batch, defect, lab, or any combination.\n\n" +
                    "Data is sourced from CDSCO's public PDFs. Updated daily. " +
                    "Each record's `source_url` links back to the original PDF."
                )
                .contact(new Contact()
                    .name("Abhiram")
                    .url("https://github.com/Tusm11/nsq-india"))
                .license(new License()
                    .name("MIT")
                    .url("https://opensource.org/licenses/MIT")));
    }
}
