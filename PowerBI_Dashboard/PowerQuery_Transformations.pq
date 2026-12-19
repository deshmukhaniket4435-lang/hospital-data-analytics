// ============================================================================
// MEDCARE BI ENTERPRISE - POWER QUERY (M) TRANSFORMATIONS & STAR SCHEMA
// ============================================================================
// Each query is completely self-contained (zero cross-query NestedJoins) to
// eliminate Formula.Firewall / Evaluating... freezes in Power BI Desktop.
// Source CSV: D:\Field project 4\hospital-data-analytics\hospital_dataset.csv
// ============================================================================

// ----------------------------------------------------------------------------
// QUERY 1: Fact_Admissions (1,200 admission records)
// ----------------------------------------------------------------------------
let
    Source = Csv.Document(
        File.Contents("D:\Field project 4\hospital-data-analytics\hospital_dataset.csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(
        PromotedHeaders,
        {
            {"Patient_ID", type text},
            {"Patient_Name", type text},
            {"Age", Int64.Type},
            {"Gender", type text},
            {"Doctor", type text},
            {"Department", type text},
            {"Admission_Date", type date},
            {"Discharge_Date", type date},
            {"Diagnosis", type text},
            {"Billing_Amount", type number},
            {"Bed_Number", type text}
        }
    ),
    Trimmed = Table.TransformColumns(
        TypedTable,
        {
            {"Patient_ID", each Text.Upper(Text.Trim(_)), type text},
            {"Doctor", each Text.Trim(_), type text},
            {"Department", each Text.Trim(_), type text},
            {"Diagnosis", each Text.Trim(_), type text},
            {"Bed_Number", each Text.Upper(Text.Trim(_)), type text}
        }
    ),
    ValidRows = Table.SelectRows(
        Trimmed,
        each [Patient_ID] <> null and [Patient_ID] <> "" and [Admission_Date] <> null
    ),
    Deduplicated = Table.Distinct(ValidRows),
    SnapshotRefDate = Date.From(List.Max(Deduplicated[Admission_Date])),
    AddCleanDisc = Table.AddColumn(
        Deduplicated,
        "Discharge_Date_Clean",
        each if [Discharge_Date] = null or [Discharge_Date] < [Admission_Date] then Date.AddDays([Admission_Date], 3) else [Discharge_Date],
        type date
    ),
    DropOldDisc = Table.RemoveColumns(AddCleanDisc, {"Discharge_Date"}),
    RenameDisc = Table.RenameColumns(DropOldDisc, {{"Discharge_Date_Clean", "Discharge_Date"}}),
    SafeBilling = Table.TransformColumns(
        RenameDisc,
        {{"Billing_Amount", each if _ = null or _ < 0 then 15000.0 else Number.Round(_, 2), type number}}
    ),
    AddLOS = Table.AddColumn(
        SafeBilling,
        "Length_of_Stay",
        each List.Max({0, Duration.Days([Discharge_Date] - [Admission_Date])}),
        Int64.Type
    ),
    AddLOSBucket = Table.AddColumn(
        AddLOS,
        "LOS_Bucket",
        each if [Length_of_Stay] <= 2 then "1-2 days"
             else if [Length_of_Stay] <= 5 then "3-5 days"
             else if [Length_of_Stay] <= 10 then "6-10 days"
             else "10+ days",
        type text
    ),
    AddLOSBucketSort = Table.AddColumn(
        AddLOSBucket,
        "LOS_Bucket_Sort",
        each if [Length_of_Stay] <= 2 then 1
             else if [Length_of_Stay] <= 5 then 2
             else if [Length_of_Stay] <= 10 then 3
             else 4,
        Int64.Type
    ),
    AddStatus = Table.AddColumn(
        AddLOSBucketSort,
        "Admission_Status",
        each if [Discharge_Date] > SnapshotRefDate then "Admitted" else "Discharged",
        type text
    ),
    IndexedFact = Table.AddIndexColumn(AddStatus, "Adm_Idx", 1, 1, Int64.Type),
    AddAdmID = Table.AddColumn(
        IndexedFact,
        "Admission_ID",
        each "ADM-" & Text.PadStart(Number.ToText([Adm_Idx]), 5, "0"),
        type text
    ),
    DupDocKey = Table.DuplicateColumn(AddAdmID, "Doctor", "Doctor_ID"),
    DupDeptKey = Table.DuplicateColumn(DupDocKey, "Department", "Department_ID"),
    DupDisKey = Table.DuplicateColumn(DupDeptKey, "Diagnosis", "Disease_ID"),
    FinalCols = Table.SelectColumns(
        DupDisKey,
        {
            "Admission_ID", "Patient_ID", "Doctor_ID", "Department_ID", "Disease_ID",
            "Admission_Date", "Discharge_Date", "Diagnosis", "Billing_Amount",
            "Bed_Number", "Length_of_Stay", "LOS_Bucket", "LOS_Bucket_Sort", "Admission_Status"
        }
    )
in
    FinalCols;


// ----------------------------------------------------------------------------
// QUERY 2: Dim_Patient (651 unique patients)
// ----------------------------------------------------------------------------
let
    Source = Csv.Document(
        File.Contents("D:\Field project 4\hospital-data-analytics\hospital_dataset.csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Selected = Table.SelectColumns(PromotedHeaders, {"Patient_ID", "Patient_Name", "Age", "Gender"}),
    Typed = Table.TransformColumnTypes(Selected, {{"Patient_ID", type text}, {"Patient_Name", type text}, {"Age", Int64.Type}, {"Gender", type text}}),
    Trimmed = Table.TransformColumns(
        Typed,
        {
            {"Patient_ID", each Text.Upper(Text.Trim(_)), type text},
            {"Patient_Name", each Text.Trim(_), type text},
            {"Gender", each Text.Proper(Text.Trim(_)), type text}
        }
    ),
    Valid = Table.SelectRows(Trimmed, each [Patient_ID] <> null and [Patient_ID] <> ""),
    DistinctPatients = Table.Distinct(Valid, {"Patient_ID"}),
    AddAgeGroup = Table.AddColumn(
        DistinctPatients,
        "Age_Group",
        each if [Age] <= 18 then "0-18 Pediatric"
             else if [Age] <= 35 then "19-35 Young Adult"
             else if [Age] <= 55 then "36-55 Middle-Aged"
             else "56+ Senior",
        type text
    ),
    AddAgeGroupSort = Table.AddColumn(
        AddAgeGroup,
        "Age_Group_Sort",
        each if [Age] <= 18 then 1
             else if [Age] <= 35 then 2
             else if [Age] <= 55 then 3
             else 4,
        Int64.Type
    ),
    Sorted = Table.Sort(AddAgeGroupSort, {{"Patient_ID", Order.Ascending}})
in
    Sorted;


// ----------------------------------------------------------------------------
// QUERY 3: Dim_Department (8 departments, Bed_Capacity summing to 120)
// ----------------------------------------------------------------------------
let
    Source = Csv.Document(
        File.Contents("D:\Field project 4\hospital-data-analytics\hospital_dataset.csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Selected = Table.SelectColumns(PromotedHeaders, {"Department"}),
    Typed = Table.TransformColumnTypes(Selected, {{"Department", type text}}),
    Trimmed = Table.TransformColumns(Typed, {{"Department", each Text.Trim(_), type text}}),
    Valid = Table.SelectRows(Trimmed, each [Department] <> null and [Department] <> ""),
    DistinctDepts = Table.Distinct(Valid),
    Renamed = Table.RenameColumns(DistinctDepts, {{"Department", "Department_Name"}}),
    AddDeptID = Table.DuplicateColumn(Renamed, "Department_Name", "Department_ID"),
    AddBeds = Table.AddColumn(
        AddDeptID,
        "Bed_Capacity",
        each if [Department_Name] = "General Medicine" then 24
             else if [Department_Name] = "Cardiology" then 18
             else if [Department_Name] = "Orthopedics" then 14
             else if [Department_Name] = "Oncology" then 14
             else if [Department_Name] = "Gynecology" then 14
             else if [Department_Name] = "Pediatrics" then 14
             else if [Department_Name] = "Neurology" then 14
             else if [Department_Name] = "Dermatology" then 8
             else 15,
        Int64.Type
    ),
    AddTarget = Table.AddColumn(AddBeds, "Target_Occupancy_Pct", each 0.80, type number),
    Reordered = Table.SelectColumns(AddTarget, {"Department_ID", "Department_Name", "Bed_Capacity", "Target_Occupancy_Pct"}),
    Sorted = Table.Sort(Reordered, {{"Department_Name", Order.Ascending}})
in
    Sorted;


// ----------------------------------------------------------------------------
// QUERY 4: Dim_Doctor (18 active doctors)
// ----------------------------------------------------------------------------
let
    Source = Csv.Document(
        File.Contents("D:\Field project 4\hospital-data-analytics\hospital_dataset.csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Selected = Table.SelectColumns(PromotedHeaders, {"Doctor", "Department"}),
    Typed = Table.TransformColumnTypes(Selected, {{"Doctor", type text}, {"Department", type text}}),
    Trimmed = Table.TransformColumns(
        Typed,
        {{"Doctor", each Text.Trim(_), type text}, {"Department", each Text.Trim(_), type text}}
    ),
    Valid = Table.SelectRows(Trimmed, each [Doctor] <> null and [Doctor] <> ""),
    DistinctDocs = Table.Distinct(Valid, {"Doctor"}),
    Renamed = Table.RenameColumns(DistinctDocs, {{"Doctor", "Doctor_Name"}, {"Department", "Department_Name"}}),
    AddDocID = Table.DuplicateColumn(Renamed, "Doctor_Name", "Doctor_ID"),
    AddDeptID = Table.DuplicateColumn(AddDocID, "Department_Name", "Department_ID"),
    AddSpec = Table.AddColumn(
        AddDeptID,
        "Specialization",
        each if [Doctor_Name] = "Dr. Rajesh Kulkarni" then "Interventional Cardiology"
             else if [Doctor_Name] = "Dr. Meenakshi Iyer" then "Clinical Cardiology"
             else if [Doctor_Name] = "Dr. Arvind Menon" then "Cardiac Electrophysiology"
             else if [Doctor_Name] = "Dr. Vikram Deshmukh" then "Neurology & Stroke Care"
             else if [Doctor_Name] = "Dr. Nandini Rao" then "Headache & Epilepsy Specialist"
             else if [Doctor_Name] = "Dr. Sandeep Malhotra" then "Joint Replacement & Trauma"
             else if [Doctor_Name] = "Dr. Kavita Joshi" then "Spine & Arthritis Surgery"
             else if [Doctor_Name] = "Dr. Anil Sharma" then "Internal Medicine"
             else if [Doctor_Name] = "Dr. Priya Nair" then "Critical & General Care"
             else if [Doctor_Name] = "Dr. Suresh Gupta" then "Diabetology & Internal Medicine"
             else if [Doctor_Name] = "Dr. Sneha Chatterjee" then "Pediatric Pulmonology"
             else if [Doctor_Name] = "Dr. Rohit Tiwari" then "General Pediatrics"
             else if [Doctor_Name] = "Dr. Aditi Kapoor" then "Clinical Dermatology"
             else if [Doctor_Name] = "Dr. Karan Bhat" then "Allergy & Skin Care"
             else if [Doctor_Name] = "Dr. Siddharth Banerjee" then "Medical Oncology"
             else if [Doctor_Name] = "Dr. Sunita Verma" then "Radiation Oncology"
             else if [Doctor_Name] = "Dr. Pooja Deshpande" then "Obstetrics & Gynecology"
             else if [Doctor_Name] = "Dr. Ritu Agarwal" then "Reproductive Medicine"
             else [Department_Name] & " Specialist",
        type text
    ),
    Reordered = Table.SelectColumns(AddSpec, {"Doctor_ID", "Doctor_Name", "Department_ID", "Department_Name", "Specialization"}),
    Sorted = Table.Sort(Reordered, {{"Doctor_Name", Order.Ascending}})
in
    Sorted;


// ----------------------------------------------------------------------------
// QUERY 5: Dim_Disease (11 distinct clinical diagnoses)
// ----------------------------------------------------------------------------
let
    Source = Csv.Document(
        File.Contents("D:\Field project 4\hospital-data-analytics\hospital_dataset.csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Selected = Table.SelectColumns(PromotedHeaders, {"Diagnosis"}),
    Typed = Table.TransformColumnTypes(Selected, {{"Diagnosis", type text}}),
    Trimmed = Table.TransformColumns(Typed, {{"Diagnosis", each Text.Trim(_), type text}}),
    Valid = Table.SelectRows(Trimmed, each [Diagnosis] <> null and [Diagnosis] <> ""),
    DistinctDis = Table.Distinct(Valid, {"Diagnosis"}),
    Renamed = Table.RenameColumns(DistinctDis, {{"Diagnosis", "Disease_Name"}}),
    AddDisID = Table.DuplicateColumn(Renamed, "Disease_Name", "Disease_ID"),
    AddPrimDept = Table.AddColumn(
        AddDisID,
        "Primary_Department",
        each if [Disease_Name] = "Heart Disease" then "Cardiology"
             else if [Disease_Name] = "Hypertension" then "Cardiology"
             else if [Disease_Name] = "Diabetes" then "General Medicine"
             else if [Disease_Name] = "Pneumonia" then "General Medicine"
             else if [Disease_Name] = "Asthma" then "Pediatrics"
             else if [Disease_Name] = "Cancer" then "Oncology"
             else if [Disease_Name] = "Arthritis" or [Disease_Name] = "Fracture Care" then "Orthopedics"
             else if [Disease_Name] = "Migraine" then "Neurology"
             else if [Disease_Name] = "Eczema" then "Dermatology"
             else if [Disease_Name] = "Anemia Care" then "Gynecology"
             else "General Medicine",
        type text
    ),
    AddCat = Table.AddColumn(
        AddPrimDept,
        "Clinical_Category",
        each if [Disease_Name] = "Heart Disease" or [Disease_Name] = "Hypertension" then "Cardiovascular"
             else if [Disease_Name] = "Diabetes" then "Metabolic & Endocrine"
             else if [Disease_Name] = "Pneumonia" or [Disease_Name] = "Asthma" then "Respiratory"
             else if [Disease_Name] = "Cancer" then "Oncology"
             else if [Disease_Name] = "Arthritis" or [Disease_Name] = "Fracture Care" then "Musculoskeletal"
             else if [Disease_Name] = "Migraine" then "Neurological"
             else if [Disease_Name] = "Eczema" then "Dermatological"
             else if [Disease_Name] = "Anemia Care" then "Hematological"
             else "General Clinical",
        type text
    ),
    Reordered = Table.SelectColumns(AddCat, {"Disease_ID", "Disease_Name", "Primary_Department", "Clinical_Category"}),
    Sorted = Table.Sort(Reordered, {{"Disease_Name", Order.Ascending}})
in
    Sorted;


// ----------------------------------------------------------------------------
// QUERY 6: Dim_Date (Pure M List.Dates calendar - zero external file dependency)
// ----------------------------------------------------------------------------
let
    StartDate = #date(2025, 12, 9),
    EndDate = #date(2026, 12, 20),
    DayCount = Duration.Days(EndDate - StartDate) + 1,
    DateList = List.Dates(StartDate, DayCount, #duration(1, 0, 0, 0)),
    DateTable = Table.FromList(DateList, Splitter.SplitByNothing(), {"Date"}, null, ExtraValues.Error),
    TypedDate = Table.TransformColumnTypes(DateTable, {{"Date", type date}}),
    AddYear = Table.AddColumn(TypedDate, "Year", each Date.Year([Date]), Int64.Type),
    AddQuarter = Table.AddColumn(AddYear, "Quarter", each "Q" & Number.ToText(Date.QuarterOfYear([Date])) & " " & Number.ToText([Year]), type text),
    AddQuarterSort = Table.AddColumn(AddQuarter, "Quarter_Sort", each [Year] * 10 + Date.QuarterOfYear([Date]), Int64.Type),
    AddMonthNum = Table.AddColumn(AddQuarterSort, "Month_Number", each Date.Month([Date]), Int64.Type),
    AddMonthName = Table.AddColumn(AddMonthNum, "Month_Name", each Date.MonthName([Date]), type text),
    AddMonthShort = Table.AddColumn(AddMonthName, "Month_Short", each Date.ToText([Date], "MMM"), type text),
    AddMonthYear = Table.AddColumn(AddMonthShort, "Month_Year", each Date.ToText([Date], "MMM yyyy"), type text),
    AddMonthYearSort = Table.AddColumn(AddMonthYear, "Month_Year_Sort", each [Year] * 100 + [Month_Number], Int64.Type),
    AddDayOfMonth = Table.AddColumn(AddMonthYearSort, "Day_of_Month", each Date.Day([Date]), Int64.Type),
    AddWeekday = Table.AddColumn(AddDayOfMonth, "Weekday", each Date.DayOfWeekName([Date]), type text),
    AddWeekdayShort = Table.AddColumn(AddWeekday, "Weekday_Short", each Date.ToText([Date], "ddd"), type text),
    AddWeekdayNum = Table.AddColumn(AddWeekdayShort, "Weekday_Num", each Date.DayOfWeek([Date], Day.Monday) + 1, Int64.Type),
    AddWeekend = Table.AddColumn(AddWeekdayNum, "Is_Weekend", each if [Weekday_Num] >= 6 then "Weekend" else "Weekday", type text)
in
    AddWeekend;


// ----------------------------------------------------------------------------
// QUERY 7: Hospital_Capacity (120 beds metadata anchored to CSV max Admission_Date)
// ----------------------------------------------------------------------------
let
    Source = Csv.Document(
        File.Contents("D:\Field project 4\hospital-data-analytics\hospital_dataset.csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Selected = Table.SelectColumns(PromotedHeaders, {"Admission_Date"}),
    Typed = Table.TransformColumnTypes(Selected, {{"Admission_Date", type date}}),
    SnapshotDate = Date.From(List.Max(Typed[Admission_Date])),
    RawCap = #table(
        {"Hospital_Name", "Total_Beds", "Snapshot_Date", "Target_Occupancy_Pct"},
        {{"MedCare Analytics Hospital", 120, SnapshotDate, 0.80}}
    ),
    CapTable = Table.TransformColumnTypes(
        RawCap,
        {
            {"Hospital_Name", type text},
            {"Total_Beds", Int64.Type},
            {"Snapshot_Date", type date},
            {"Target_Occupancy_Pct", type number}
        }
    )
in
    CapTable;
