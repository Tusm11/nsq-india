package in.nsq.api.alert;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.time.LocalDate;

public record StatsDto(
    @JsonProperty("total_alerts") long totalAlerts,
    @JsonProperty("coverage_start") LocalDate coverageStart,
    @JsonProperty("coverage_end") LocalDate coverageEnd
) {}
