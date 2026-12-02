let
    Origen = Csv.Document("sprint,fecha_fin,orden#(lf)S01,2026-06-12,1#(lf)S02,2026-06-26,2#(lf)S03,2026-07-10,3#(lf)S04,2026-07-24,4#(lf)S05,2026-08-07,5#(lf)S06,2026-08-21,6#(lf)S07,2026-09-04,7#(lf)S08,2026-09-18,8#(lf)S09,2026-10-02,9#(lf)S10,2026-10-16,10#(lf)S11,2026-10-30,11#(lf)S12,2026-11-13,12", [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars=true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {{"fecha_fin", type date}, {"orden", Int64.Type}}, "en-US")
in
    Tipos