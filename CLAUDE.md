# MSP Export

Pure Python library for parsing Microsoft Project files (MPP binary and XML formats) to JSON. No Java required.

## Knowledge Base

Deep context lives in **knowledge-mcp** under `msp_export`:

- `msp_export:overview` -- project scope, key concepts (OLE2, MPP14, record size variance, VarMeta)
- `msp_export:reference/binary-format` -- record sizes, analysis tools, output schema, limitations
- `msp_export:diagram/pipeline-overview` -- 5-stage parsing pipeline architecture
- `msp_export:training/*` -- CBA Microsoft Project training curriculum (13 lessons)

## Dev Commands

```bash
# Install
pip install -r requirements.txt

# Parse MPP/XML to JSON
python src/msp_export.py project.mpp output.json --pretty
python src/msp_export.py project.xml output.json

# Validate: MPP vs XML should produce identical output
python src/msp_export.py test_data/"Downtown Bank MPP.mpp" /tmp/mpp.json --pretty
python src/msp_export.py test_data/"Downtown Bank XML.xml" /tmp/xml.json --pretty
diff /tmp/mpp.json /tmp/xml.json

# Analyze binary format
python src/detect_version.py project.mpp
python src/identify_remaining.py project.mpp
```

## Tech Stack

- **Python 3.11+**, **olefile** (OLE2 parsing), **xml.etree** (stdlib XML)
