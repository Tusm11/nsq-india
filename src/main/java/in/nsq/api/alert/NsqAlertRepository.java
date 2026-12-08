package in.nsq.api.alert;

import java.time.LocalDate;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface NsqAlertRepository extends JpaRepository<NsqAlert, Long> {

    /**
     * /alerts query, now with proper joins on lab -> state.
     * - :stateSlug matches lab.state.slug exactly (null = no state filter).
     *   Rows with lab_id = NULL are excluded when a state is requested.
     * - :reportedBy still substring-matches the raw text column, for the
     *   long tail of unresolved reporters.
     */
    @Query("""
        SELECT a FROM NsqAlert a
        LEFT JOIN a.lab l
        LEFT JOIN l.state s
        WHERE a.sourcePeriod >= :since
          AND a.sourcePeriod >= :yearStart
          AND a.sourcePeriod <= :yearEnd
          AND (:includeSpurious = TRUE OR a.sourceType <> 'cdsco_spurious')
          AND (CAST(:manufacturer AS string) IS NULL
               OR LOWER(a.manufacturer) LIKE LOWER(CONCAT('%', CAST(:manufacturer AS string), '%')))
          AND (CAST(:product AS string) IS NULL
               OR LOWER(a.product) LIKE LOWER(CONCAT('%', CAST(:product AS string), '%')))
          AND (CAST(:batch AS string) IS NULL
               OR LOWER(a.batch) LIKE LOWER(CONCAT('%', CAST(:batch AS string), '%')))
          AND (CAST(:sourceType AS string) IS NULL
               OR LOWER(a.sourceType) LIKE LOWER(CONCAT('%', CAST(:sourceType AS string), '%')))
          AND (CAST(:reportedBy AS string) IS NULL
               OR LOWER(a.reportedBy) LIKE LOWER(CONCAT('%', CAST(:reportedBy AS string), '%')))
          AND (CAST(:defect AS string) IS NULL
               OR LOWER(a.nsqResult) LIKE LOWER(CONCAT('%', CAST(:defect AS string), '%')))
          AND (CAST(:stateSlug AS string) IS NULL
               OR s.slug = CAST(:stateSlug AS string))
        ORDER BY a.sourcePeriod DESC, a.serialNo ASC
    """)
    Page<NsqAlert> search(
        @Param("since") LocalDate since,
        @Param("yearStart") LocalDate yearStart,
        @Param("yearEnd") LocalDate yearEnd,
        @Param("includeSpurious") boolean includeSpurious,
        @Param("manufacturer") String manufacturer,
        @Param("product") String product,
        @Param("batch") String batch,
        @Param("sourceType") String sourceType,
        @Param("reportedBy") String reportedBy,
        @Param("defect") String defect,
        @Param("stateSlug") String stateSlug,
        Pageable pageable
    );

    @Query("""
        SELECT new in.nsq.api.alert.StatsDto(
          COUNT(a),
          MIN(a.sourcePeriod),
          MAX(a.sourcePeriod)
        )
        FROM NsqAlert a
        WHERE a.sourceType <> 'cdsco_spurious'
    """)
    StatsDto stats();
}
