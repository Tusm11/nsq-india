package in.nsq.api.alert;

import com.fasterxml.jackson.annotation.JsonIgnore;
import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import java.time.LocalDate;
import java.time.OffsetDateTime;

@Entity
@Table(name = "nsq_alerts")
public class NsqAlert {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @JsonIgnore
    private Long id;

    @Column(name = "source_period", nullable = false)
    private LocalDate sourcePeriod;

    @Column(name = "source_url")
    private String sourceUrl;

    @Column(name = "source_type", nullable = false)
    private String sourceType;

    @Column(name = "s_no", nullable = false)
    @JsonProperty("s_no")
    private Integer serialNo;

    @Column(name = "page")
    private Integer page;

    @Column(name = "product", nullable = false)
    private String product;

    @Column(name = "batch")
    private String batch;

    @Column(name = "mfg_date")
    private String mfgDate;

    @Column(name = "exp_date")
    private String expDate;

    @Column(name = "manufacturer")
    private String manufacturer;

    @Column(name = "nsq_result")
    private String nsqResult;

    // Raw reporter string from the PDF. Kept for backward-compat and as a
    // fallback when lab_id couldn't be resolved.
    @Column(name = "reported_by")
    private String reportedBy;

    @ManyToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "lab_id")
    private Lab lab;

    @Column(name = "extracted_at")
    @JsonIgnore
    private OffsetDateTime extractedAt;

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }
    public LocalDate getSourcePeriod() { return sourcePeriod; }
    public void setSourcePeriod(LocalDate sourcePeriod) { this.sourcePeriod = sourcePeriod; }
    public String getSourceUrl() { return sourceUrl; }
    public void setSourceUrl(String sourceUrl) { this.sourceUrl = sourceUrl; }
    public String getSourceType() { return sourceType; }
    public void setSourceType(String sourceType) { this.sourceType = sourceType; }
    public Integer getSerialNo() { return serialNo; }
    public void setSerialNo(Integer serialNo) { this.serialNo = serialNo; }
    public Integer getPage() { return page; }
    public void setPage(Integer page) { this.page = page; }
    public String getProduct() { return product; }
    public void setProduct(String product) { this.product = product; }
    public String getBatch() { return batch; }
    public void setBatch(String batch) { this.batch = batch; }
    public String getMfgDate() { return mfgDate; }
    public void setMfgDate(String mfgDate) { this.mfgDate = mfgDate; }
    public String getExpDate() { return expDate; }
    public void setExpDate(String expDate) { this.expDate = expDate; }
    public String getManufacturer() { return manufacturer; }
    public void setManufacturer(String manufacturer) { this.manufacturer = manufacturer; }
    public String getNsqResult() { return nsqResult; }
    public void setNsqResult(String nsqResult) { this.nsqResult = nsqResult; }
    public String getReportedBy() { return reportedBy; }
    public void setReportedBy(String reportedBy) { this.reportedBy = reportedBy; }
    public Lab getLab() { return lab; }
    public void setLab(Lab lab) { this.lab = lab; }
    public OffsetDateTime getExtractedAt() { return extractedAt; }
    public void setExtractedAt(OffsetDateTime extractedAt) { this.extractedAt = extractedAt; }
}
