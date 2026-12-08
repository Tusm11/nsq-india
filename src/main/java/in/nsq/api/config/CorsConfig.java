package in.nsq.api.config;

import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.config.annotation.CorsRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

/**
 * CORS for a public, read-only API. exposedHeaders lets browser JS actually
 * read the meta headers set by MetaHeadersFilter.
 */
@Configuration
public class CorsConfig implements WebMvcConfigurer {

    @Override
    public void addCorsMappings(CorsRegistry r) {
        r.addMapping("/**")
            .allowedOrigins("*")
            .allowedMethods("GET")
            .allowedHeaders("*")
            .exposedHeaders(
                "X-Source", "X-Attribution", "X-Api-Version",
                "X-Coverage-Start", "X-Coverage-End", "X-Data-Freshness"
            )
            .maxAge(3600);
    }
}
