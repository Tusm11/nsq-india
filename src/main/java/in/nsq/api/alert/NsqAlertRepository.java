package in.nsq.api.alert;

import java.time.LocalDate;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface NsqAlertRepository extends JpaRepository<NsqAlert, Long> {

    // Each nullable string parameter is explicitly cast to string so pgjdbc
    // binds it as text (not bytea), which lower()/like need. Without the cast,
    // a null parameter would be sent with type OTHER and Postgres errors with
    // "function lower(bytea) does not exist".
    @Query("""
        SELECT a FROM NsqAlert a
        WHERE (CAST(:batch AS string) IS NULL
               OR LOWER(a.batch) LIKE LOWER(CONCAT('%', CAST(:batch AS string), '%')))
          AND (CAST(:product AS string) IS NULL
               OR LOWER(a.product) LIKE LOWER(CONCAT('%', CAST(:product AS string), '%')))
          AND (CAST(:manufacturer AS string) IS NULL
               OR LOWER(a.manufacturer) LIKE LOWER(CONCAT('%', CAST(:manufacturer AS string), '%')))
          AND (CAST(:period AS date) IS NULL OR a.sourcePeriod = CAST(:period AS date))
        ORDER BY a.sourcePeriod DESC, a.serialNo ASC
    """)
    Page<NsqAlert> search(
        @Param("batch") String batch,
        @Param("product") String product,
        @Param("manufacturer") String manufacturer,
        @Param("period") LocalDate period,
        Pageable pageable
    );
}
