"""Write a Bambu Studio project 3MF: one object, several parts, each with its own filament."""
import io, json, uuid, zipfile, numpy as np, trimesh
from PIL import Image

def _mesh_xml(oid, m):
    v = np.asarray(m.vertices, float); f = np.asarray(m.faces, int)
    vs = "\n".join(f'     <vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in v)
    fs = "\n".join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in f)
    return (f'  <object id="{oid}" p:UUID="{uuid.uuid4()}" type="model">\n   <mesh>\n    <vertices>\n{vs}\n    </vertices>\n'
            f'    <triangles>\n{fs}\n    </triangles>\n   </mesh>\n  </object>\n')

def write(path, parts, project_settings, filament_colours, filament_ids, filament_types, filament_settings,
          name="Fanbox Frontplatte", center=(128.0, 128.0), thumb=None):
    """parts: list of (name, trimesh, filament_no starting at 1)"""
    NS = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
          'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
          'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
    objs = "".join(_mesh_xml(i + 1, m) for i, (_, m, _) in enumerate(parts))
    obj_model = (f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {NS}>\n'
                 f' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n{objs} </resources>\n <build/>\n</model>\n')
    top = len(parts) + 1
    comps = "".join(f'    <component p:path="/3D/Objects/object_1.model" objectid="{i + 1}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0" />\n'
                    for i in range(len(parts)))
    main = (f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {NS}>\n'
            f' <metadata name="Application">BambuStudio-02.09.02.62</metadata>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
            f' <metadata name="Title">{name}</metadata>\n <resources>\n  <object id="{top}" p:UUID="{uuid.uuid4()}" type="model">\n   <components>\n{comps}   </components>\n  </object>\n </resources>\n'
            f' <build p:UUID="{uuid.uuid4()}">\n  <item objectid="{top}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 {center[0]} {center[1]} 0" printable="1" />\n </build>\n</model>\n')
    nf = sum(len(m.faces) for _, m, _ in parts)
    ps = "".join(f'''    <part id="{i + 1}" subtype="normal_part" uuid="{uuid.uuid4()}">
      <metadata key="name" value="{pn}"/>
      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
      <metadata key="source_object_id" value="{i}"/>
      <metadata key="source_volume_id" value="0"/>
      <metadata key="extruder" value="{fil}"/>
      <mesh_stat face_count="{len(m.faces)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>
''' for i, (pn, m, fil) in enumerate(parts))
    settings = f'''<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="{top}">
    <metadata key="name" value="{name}"/>
    <metadata key="extruder" value="{parts[0][2]}"/>
    <metadata face_count="{nf}"/>
{ps}  </object>
  <plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="plater_name" value=""/>
    <metadata key="locked" value="false"/>
    <metadata key="filament_map_mode" value="Auto For Flush"/>
    <metadata key="filament_maps" value="{' '.join('1' for _ in filament_colours)}"/>
    <metadata key="thumbnail_file" value="Metadata/plate_1.png"/>
    <model_instance>
      <metadata key="object_id" value="{top}"/>
      <metadata key="instance_id" value="0"/>
      <metadata key="identify_id" value="100"/>
    </model_instance>
  </plate>
  <assemble>
   <assemble_item object_id="{top}" instance_id="0" transform="1 0 0 0 1 0 0 0 1 {center[0]} {center[1]} 0" offset="0 0 0" />
  </assemble>
</config>
'''
    project_settings_in = project_settings
    project_settings = dict(project_settings or {})
    cfg = dict(project_settings)
    k = len(filament_colours)
    cfg["filament_colour"] = list(filament_colours)
    cfg["filament_ids"] = list(filament_ids); cfg["filament_type"] = list(filament_types)
    cfg["filament_settings_id"] = list(filament_settings)
    # every other per-filament list: keep the length in step with the filament count
    n0 = len(project_settings.get("filament_colour", []))
    for key, val in project_settings.items():
        if key in ("filament_colour", "filament_ids", "filament_type", "filament_settings_id"):
            continue
        if isinstance(val, list) and n0 and len(val) == n0 and key.startswith("filament"):
            cfg[key] = (val * k)[:k] if len(val) < k else val[:k]
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
          ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
          ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
          ' <Default Extension="png" ContentType="image/png"/>\n <Default Extension="gcode" ContentType="text/x.gcode"/>\n</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
            ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
            + (' <Relationship Target="/Metadata/plate_1.png" Id="rel-2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"/>\n' if thumb else '')
            + '</Relationships>')
    mrels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
             ' <Relationship Target="/3D/Objects/object_1.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct); z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", main); z.writestr("3D/_rels/3dmodel.model.rels", mrels)
        z.writestr("3D/Objects/object_1.model", obj_model)
        z.writestr("Metadata/model_settings.config", settings)
        if project_settings_in is not None:
            z.writestr("Metadata/project_settings.config", json.dumps(cfg, indent=4))
        if thumb:
            b = io.BytesIO(); im = Image.open(thumb).convert("RGB"); im.thumbnail((512, 512)); im.save(b, "PNG")
            z.writestr("Metadata/plate_1.png", b.getvalue())
