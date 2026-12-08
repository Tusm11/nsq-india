package in.nsq.api.web;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

/**
 * Attaches API meta headers to every response. CORS config exposes these
 * so browser-side JS can read them.
 */
@Component
public class MetaHeadersFilter extends OncePerRequestFilter {

    private static final String SOURCE = "CDSCO (Central Drugs Standard Control Organisation)";
    private static final String ATTRIBUTION =
        "Data from CDSCO NSQ alerts, Government of India. Not an official source.";
    private static final String API_VERSION = "v1";

    @Override
    protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain)
            throws ServletException, IOException {
        res.setHeader("X-Source", SOURCE);
        res.setHeader("X-Attribution", ATTRIBUTION);
        res.setHeader("X-Api-Version", API_VERSION);
        chain.doFilter(req, res);
    }
}
