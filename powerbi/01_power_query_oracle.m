// 01_power_query_oracle.m  |  Power BI Desktop > Get Data > Blank Query > Advanced Editor
// Requires Oracle Client / ODP.NET installed. Replace host/service with your own.
// One query per view; create each as a separate query and paste the matching block.

// ---------- Query: FlightDetail ----------
let
    Source  = Oracle.Database("localhost:1521/XEPDB1", [HierarchicalNavigation = true]),
    Schema  = Source{[Schema = "AIRLINE_DW"]}[Data],
    View    = Schema{[Name = "VW_FLIGHT_DETAIL"]}[Data],
    Typed   = Table.TransformColumnTypes(View, {
                 {"FLIGHT_DATE", type date}, {"DEPARTURE_DELAY", Int64.Type}, {"ARRIVAL_DELAY", Int64.Type},
                 {"CANCELLED", Int64.Type}, {"DIVERTED", Int64.Type}, {"IS_COMPLETED", Int64.Type},
                 {"IS_ARR_DELAYED_15", Int64.Type}, {"IS_DEP_DELAYED_15", Int64.Type}})
in
    Typed

// ---------- Query: Airport (for map & destination role) ----------
let
    Source = Oracle.Database("localhost:1521/XEPDB1", [HierarchicalNavigation = true]),
    Tbl    = Source{[Schema = "AIRLINE_DW"]}[Data]{[Name = "DIM_AIRPORT"]}[Data]
in
    Tbl

// ---------- CSV FALLBACK (no Oracle on this machine) ----------
// let
//     Source = Csv.Document(File.Contents("C:\path\to\data\clean\fact_flight.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
//     Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true])
// in Promoted
