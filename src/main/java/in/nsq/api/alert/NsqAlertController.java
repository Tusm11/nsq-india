package in.nsq.api.alert;

import java.time.LocalDate;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/alerts")
public class NsqAlertController {

    private static final LocalDate SINCE_UNSET = LocalDate.of(1900, 1, 1);
    private static final LocalDate YEAR_UNSET_START = LocalDate.of(1900, 1, 1);
    private static final LocalDate YEAR_UNSET_END = LocalDate.of(2999, 12, 31);

    private final NsqAlertRepository repository;

    public NsqAlertController(NsqAlertRepository repository) {
        this.repository = repository;
    }

    @GetMapping
    public Page<NsqAlert> list(
            @RequestParam(required = false) Integer year,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate since,
            @RequestParam(required = false) String manufacturer,
            @RequestParam(required = false) String product,
            @RequestParam(required = false) String batch,
            @RequestParam(required = false) String sourceType,
            @RequestParam(required = false) String reportedBy,
            @RequestParam(required = false) String defect,
            @RequestParam(required = false) String state,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "50") int size) {

        int cappedSize = Math.min(Math.max(size, 1), 200);
        LocalDate effectiveSince = since != null ? since : SINCE_UNSET;
        LocalDate yStart = year != null ? LocalDate.of(year, 1, 1) : YEAR_UNSET_START;
        LocalDate yEnd = year != null ? LocalDate.of(year, 12, 31) : YEAR_UNSET_END;
        boolean includeSpurious = sourceType != null
            && sourceType.toLowerCase().contains("spurious");
        String stateSlug = (state != null && !state.isBlank())
            ? state.toLowerCase().trim() : null;

        return repository.search(
            effectiveSince, yStart, yEnd, includeSpurious,
            manufacturer, product, batch, sourceType, reportedBy, defect, stateSlug,
            PageRequest.of(Math.max(page, 0), cappedSize));
    }

    @GetMapping("/{id}")
    public ResponseEntity<NsqAlert> one(@PathVariable Long id) {
        return repository.findById(id)
            .map(ResponseEntity::ok)
            .orElseGet(() -> ResponseEntity.notFound().build());
    }

    @GetMapping("/stats")
    public StatsDto stats() {
        return repository.stats();
    }
}
