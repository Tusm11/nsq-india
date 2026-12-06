//this file is responsible for the NsqAlertController.
package in.nsq.api.alert;
// The NsqAlertController class is a REST controller that handles HTTP requests related to NsqAlert entities. It provides an endpoint to retrieve a paginated list of alerts based on various filter criteria.
import java.time.LocalDate;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController // @RestController annotation is used to mark a class as a RESTful web service controller. It combines the functionality of @Controller and @ResponseBody annotations, allowing the class to handle HTTP requests and return JSON or XML responses directly.
@RequestMapping("/alerts")
public class NsqAlertController {

    private final NsqAlertRepository repository;

    public NsqAlertController(NsqAlertRepository repository) {
        this.repository = repository;
    }

    @GetMapping // @GetMapping annotation is used to map HTTP GET requests to a specific handler method. In this case, it maps the "/alerts" endpoint to the list() method, which retrieves a paginated list of NsqAlert entities based on the provided filter criteria.
    public Page<NsqAlert> list(
        @RequestParam(required = false) String batch,
        @RequestParam(required = false) String product,
        @RequestParam(required = false) String manufacturer,
        @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate period,
        @RequestParam(defaultValue = "0") int page,
        @RequestParam(defaultValue = "50") int size
    ) {
        int cappedSize = Math.min(Math.max(size, 1), 200);
        return repository.search(batch, product, manufacturer, period,
            PageRequest.of(Math.max(page, 0), cappedSize));
    }
}
