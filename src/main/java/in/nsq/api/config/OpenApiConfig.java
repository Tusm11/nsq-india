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
                    "**~10,300 alerts**, March 2013 - present. Filter by year, state, product, brand, " +
                    "manufacturer, batch, defect, reporting lab, or reporting source.\n\n" +
                    "Sources: CDSCO's legacy PDF monthlies (pre-2019) and CDSCO's newer HTML endpoint (2019-present). " +
                    "Updated monthly via scheduled scraper. Each record's `source_url` links back to the original source."
                )
                .contact(new Contact()
                    .name("Abhiram")
                    .url("https://github.com/Tusm11/nsq-india"))
                .license(new License()
                    .name("MIT")
                    .url("https://opensource.org/licenses/MIT")));
    }
}
