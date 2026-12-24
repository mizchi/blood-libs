///|
fn main {
  for name in [
    "alltypes_dictionary", "alltypes_plain", "delta_binary_packed",
    "delta_encoding_optional_column", "delta_encoding_required_column",
    "int32_with_null_pages",
  ] {
    let file = try! @parquet.read_file(name + ".parquet")
    let rows = file.rows()
    for i, column in file.columns() {
      match column.column_type() {
        Int32 | Int64 => {
          let values = rows.map(fn(row) {
            match row[i] {
              Int32(n) => n.to_string()
              Int64(n) => n.to_string()
              Null => "null"
              _ => abort("expected an integer")
            }
          })
          println(name + "\t" + column.name() + "\t" + values.join(","))
        }
        _ => ()
      }
    }
  }
}
