# SPDX-License-Identifier: GPL-3.0-or-later
"""Controlled public-operator SMD export with observed corner provenance."""
import hashlib
import json
import os
import struct
import shutil
from contextlib import contextmanager
import uuid
from array import array
from pathlib import Path
import bpy
from . import attachment, export, pose_proof, smd
from .schema import require


def remove_staging_directory(stage, parent):
    """Verify containment on every attempt, including deferred cleanup."""
    require(stage.resolve().parent==parent and not stage.is_symlink() and stage.name.startswith('.vtmb-cloth-'),
            'Refusing cleanup outside the verified export staging parent')
    if stage.exists():
        shutil.rmtree(stage)


def defer_staging_cleanup(stage, parent):
    """Retry only Windows sharing/lock violations without blocking Blender."""
    attempts=0

    def retry():
        nonlocal attempts
        attempts+=1
        try:
            remove_staging_directory(stage,parent)
        except OSError as exc:
            if getattr(exc,'winerror',None) in (32,33) and attempts<8:
                return min(0.5*2**attempts,5.0)
            print(f'VTMB Cloth: temporary export cleanup stopped: {stage}: {exc}')
        except ValueError as exc:
            print(f'VTMB Cloth: temporary export cleanup refused: {exc}')
        return None

    bpy.app.timers.register(retry,first_interval=0.5)


@contextmanager
def staging_directory(parent, cleanup_warnings=None):
    """Inherit the chosen output parent's Windows access permissions.

    Python 3.13 TemporaryDirectory uses mkdir(0700), which can exclude the
    caller's restricted-token SID and make its own directory inaccessible.
    Ordinary mkdir inherits the already-authorized output directory's ACL.
    """
    parent=Path(parent).resolve()
    stage=parent/('.vtmb-cloth-'+uuid.uuid4().hex)
    stage.mkdir()
    try:
        yield stage
    finally:
        try:
            remove_staging_directory(stage,parent)
        except OSError as exc:
            if getattr(exc,'winerror',None) not in (32,33):
                raise
            message=f'Temporary file is locked; cleanup will retry in the background: {stage}'
            print('VTMB Cloth: '+message)
            if cleanup_warnings is not None:
                cleanup_warnings.append(message)
            defer_staging_cleanup(stage,parent)


class Capture:
    def __init__(self, document, targets):
        self.document=document
        self.before={o.as_pointer() for o in bpy.data.objects}
        self.targets={o.as_pointer() for o in targets}
        self.snapshots=[]
        self.digests=set()
        self.raw_digests=set()
        self.errors=[]
        self.busy=False
        self.bindings={b['vertex']:b['node'] for m in document['reference']['meshes'] for b in m['bindings']}

    def collect(self, scene, depsgraph):
        if self.busy:
            return
        self.busy=True
        try:
            for obj in scene.objects:
                if obj.type!='MESH' or obj.mode!='OBJECT':
                    continue
                if obj.as_pointer() in self.before and obj.as_pointer() not in self.targets:
                    continue
                mesh=obj.data
                if not all(n in mesh.attributes for n in attachment.ATTRIBUTES) or not mesh.uv_layers.active:
                    continue
                if len(mesh.polygons)!=len(self.document['reference']['triangles']):
                    continue
                # Most depsgraph events expose the same mesh repeatedly. Hash
                # bulk Blender buffers before doing per-corner decimal/weight
                # conversion; only distinct states need a full snapshot.
                h=hashlib.sha256()
                for data,field,width,kind in ((mesh.vertices,'co',3,'f'),
                                             (mesh.corner_normals,'vector',3,'f'),
                                             (mesh.uv_layers.active.data,'uv',2,'f'),
                                             (mesh.loops,'vertex_index',1,'i'),
                                             (mesh.polygons,'material_index',1,'i'),
                                             (mesh.polygons,'loop_start',1,'i'),
                                             (mesh.polygons,'loop_total',1,'i')):
                    values=array(kind,[0])*(len(data)*width)
                    data.foreach_get(field,values)
                    h.update(values.tobytes())
                for name,kind in attachment.ATTRIBUTES.items():
                    attribute=mesh.attributes[name]
                    require(attribute.domain=='CORNER','Exporter changed provenance domain')
                    width=3 if kind=='FLOAT_VECTOR' else 1
                    values=array('f' if width==3 else 'i',[0])*(len(attribute.data)*width)
                    attribute.data.foreach_get('vector' if width==3 else 'value',values)
                    h.update(values.tobytes())
                weights={vertex.index:[(obj.vertex_groups[g.group].name,g.weight) for g in vertex.groups]
                         for vertex in mesh.vertices}
                h.update(repr(weights).encode())
                h.update(repr([m.name if m else None for m in mesh.materials]).encode())
                raw_digest=h.digest()
                if raw_digest in self.raw_digests:
                    continue
                self.raw_digests.add(raw_digest)
                faces=[]
                normals=mesh.corner_normals
                uv=mesh.uv_layers.active.data
                attributes=mesh.attributes
                valid=True
                for face in mesh.polygons:
                    if len(face.loop_indices)!=3 or face.material_index>=len(mesh.materials) or mesh.materials[face.material_index] is None:
                        valid=False
                        break
                    corners=[]
                    for index in face.loop_indices:
                        source=attributes['vtmb_source_vertex'].data[index].value
                        if not 0<=source<len(self.document['reference']['vertices']):
                            valid=False
                            break
                        original=self.document['reference']['vertices'][source]['exported']
                        if original is None or attributes['vtmb_node'].data[index].value!=self.bindings.get(source,-1):
                            valid=False
                            break
                        if struct.pack('<3f',*attributes['vtmb_source_normal'].data[index].vector)!=struct.pack('<3f',*original['normal']):
                            valid=False
                            break
                        vertex=mesh.vertices[mesh.loops[index].vertex_index]
                        corner={'position':list(vertex.co),'normal':list(normals[index].vector),
                                'uv':list(uv[index].uv),'skinning':weights[vertex.index]}
                        corners.append({'source':source,'key':export.corner_key(corner,normalize_skin=True)})
                    if not valid:
                        break
                    faces.append({'material':mesh.materials[face.material_index].name,'corners':corners})
                if valid:
                    digest=hashlib.sha256(repr(faces).encode()).hexdigest()
                    if digest not in self.digests:
                        # Bound memory even if a third-party exporter generates
                        # many distinct intermediate meshes. Fail closed later.
                        require(len(self.snapshots)<32,'Too many distinct export states')
                        self.digests.add(digest)
                        self.snapshots.append(faces)
        except Exception as exc:
            if len(self.errors)<5:
                self.errors.append(str(exc))
        finally:
            self.busy=False


def export_target(context, document):
    require(context.mode=='OBJECT','Switch to Object Mode before exporting')
    settings=context.scene.vtmb_cloth
    require(settings.geometry_session is None, 'Update cloth or restore geometry positions before exporting')
    objects=attachment.validate(settings,context.scene,document)
    require(len(objects)==1,'This release exports one unsplit REF object')
    return objects[0]


def check_ref(context, obj):
    require(context.mode=='OBJECT','Switch to Object Mode before exporting')
    modifiers=[m for m in obj.modifiers if m.type=='ARMATURE']
    require(len(modifiers)==1 and len(obj.modifiers)==1,'Unchanged export supports only the real Armature modifier')
    modifier=modifiers[0]
    require(modifier.object and modifier.use_vertex_groups and not modifier.use_bone_envelopes and not modifier.vertex_group,
            'Unsupported Armature skinning settings')
    rig=modifier.object
    require(context.scene.objects.get(rig.name)==rig,'Reference armature must belong to the current scene')
    pose_proof.validate_rig(rig)
    require(obj.data.shape_keys is None or all(k.value==0 for k in obj.data.shape_keys.key_blocks),
            'Set shape-key values to zero before unchanged export')
    return rig


def export_raw(context, obj, directory, capture=None):
    """Run Source Tools for one REF and restore Blender state before returning."""
    scene_name=context.scene.name
    rig=check_ref(context,obj)
    visibility={item.name:(item.hide_viewport,item.hide_select,item.hide_get(view_layer=context.view_layer))
                for item in (obj,rig)}
    vs=getattr(context.scene,'vs',None)
    fields=('export_path','export_format','up_axis','qc_compile')
    require(vs is not None and all(hasattr(vs,f) for f in fields),'Enable an SMD exporter exposing the Source Tools scene settings')
    operator=bpy.ops.export_scene.smd
    require('collection' in operator.get_rna_type().properties.keys(),'Installed SMD exporter lacks collection export capability')
    saved={f:getattr(vs,f) for f in fields}
    skeleton_options=getattr(rig.data,'vs',None)
    implicit_zero=getattr(skeleton_options,'implicit_zero_bone',None)
    rig_name=rig.name
    rig_subdirs={item.name:item.vs.subdir for item in context.scene.objects
                 if item.type=='ARMATURE' and hasattr(getattr(item,'vs',None),'subdir')}
    selected=[o.name for o in context.selected_objects]
    active=context.view_layer.objects.active.name if context.view_layer.objects.active else None
    name='VTMB_STAGE_'+uuid.uuid4().hex
    ticket=uuid.uuid4().hex
    callback=capture.collect if capture is not None else None
    try:
        collection=bpy.data.collections.new(name)
        collection['vtmb_export_ticket']=ticket
        context.scene.collection.children.link(collection)
        collection.objects.link(obj)
        # Exporters bake the real skeleton through selection operators.
        # A hidden/unselectable rig can yield an empty bake even though its
        # modifier and bones are valid. Link both dependencies into the
        # temporary visible collection, without changing their ownership.
        collection.objects.link(rig)
        for item in (obj,rig):
            item.hide_viewport=False
            item.hide_select=False
            item.hide_set(False,view_layer=context.view_layer)
        context.scene.vs.export_path=str(directory)
        context.scene.vs.export_format='SMD'
        context.scene.vs.up_axis='Z'
        context.scene.vs.qc_compile=False
        if implicit_zero is not None:
            skeleton_options.implicit_zero_bone=False
        context.view_layer.update()
        require(operator.poll(),'SMD exporter is not ready; refresh its export list and try again')
        if callback is not None:
            bpy.app.handlers.depsgraph_update_post.append(callback)
        status=operator(collection=name)
        require(status=={'FINISHED'},'SMD exporter did not finish; output withheld')
        files=list(directory.rglob('*.smd'))
        require(len(files)==1,'Exporter did not produce exactly one REF SMD')
        return files[0]
    finally:
        if callback is not None and callback in bpy.app.handlers.depsgraph_update_post:
            bpy.app.handlers.depsgraph_update_post.remove(callback)
        scene=bpy.data.scenes.get(scene_name)
        if scene:
            for field,value in saved.items():
                setattr(scene.vs,field,value)
            current_rig=scene.objects.get(rig_name)
            if current_rig is not None and implicit_zero is not None:
                current_rig.data.vs.implicit_zero_bone=implicit_zero
            for armature_name,subdir in rig_subdirs.items():
                armature=scene.objects.get(armature_name)
                if armature is not None:
                    armature.vs.subdir=subdir
        collection=bpy.data.collections.get(name)
        if collection and collection.get('vtmb_export_ticket')==ticket:
            bpy.data.collections.remove(collection)
        # Object IDs can have been remapped by the exporter's Undo restore.
        for current in context.view_layer.objects:
            current.select_set(current.name in selected)
        context.view_layer.objects.active=context.view_layer.objects.get(active) if active else None
        for object_name,(hidden,unselectable,layer_hidden) in visibility.items():
            item=context.view_layer.objects.get(object_name)
            if item is not None:
                item.hide_set(layer_hidden,view_layer=context.view_layer)
                item.hide_viewport=hidden
                item.hide_select=unselectable


def export_sources(context, output_directory, reference_name, document):
    """Publish a NEW folder atomically after complete actual-file validation."""
    obj=export_target(context,document)
    rig=check_ref(context,obj)
    authored_rest=document.get('vtmb_cloth_pending_bind_pose')
    if authored_rest is not None:
        require(pose_proof.rest_digest(rig)==authored_rest,
                'Reference skeleton changed since cloth generation; recapture and regenerate cloth')
    before=pose_proof.signature(rig)
    output_directory=Path(output_directory).resolve()
    require(not output_directory.exists(),'Output folder already exists; choose another export location')
    require(output_directory.parent.is_dir(),'Choose an existing output directory')
    require(Path(reference_name).name==reference_name and reference_name.lower().endswith('.smd'), 'Invalid REF filename')
    capture=Capture(document,[obj])
    cleanup_warnings=[]
    with staging_directory(output_directory.parent,cleanup_warnings) as stage:
        raw=stage/'raw'
        raw.mkdir()
        raw_path=export_raw(context,obj,raw,capture)
        obj=export_target(context,document)
        rig=check_ref(context,obj)
        require(pose_proof.signature(rig)==before,'Reference skeleton changed during export')
        reference=None
        if authored_rest is None:
            reference=export.canonical_pose(document)
            pose_proof.prove_live(context,rig,reference,stage,reconstructed=True)
            export_target(context,document)
        smd_text,vcloth_text,report=export.adapt(document,raw_path.read_text(encoding='utf-8-sig'),
                                               capture.snapshots,reference_name,reference)
        report.update(captured_states=len(capture.snapshots),capture_errors=capture.errors,
                      normal_policy='preserved-source-corners',
                      rest_pose_proof='Exported REF bind pose' if authored_rest is not None else 'Stored VCLOTH bind pose',
                      spring_parameter_edits=json.loads(context.scene.vtmb_cloth.edit_log))
        publish=stage/'publish'
        publish.mkdir()
        (publish/reference_name).write_text(smd_text,encoding='utf-8',newline='\n')
        (publish/Path(reference_name).with_suffix('.vcloth').name).write_text(vcloth_text,encoding='utf-8',newline='\n')
        (publish/'export-report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        require(not output_directory.exists(),'Output appeared during export; existing output retained')
        require(publish.resolve().parent==stage,'Invalid publish directory')
        os.rename(publish,output_directory)
    if cleanup_warnings:
        report['cleanup_warnings']=cleanup_warnings
    return report


def export_sidecar(context, reference_path, document):
    """Validate against the chosen REF and save a sidecar in a fresh folder."""
    obj=export_target(context,document)
    rig=check_ref(context,obj)
    reference_path=Path(reference_path).resolve(strict=True)
    require(reference_path.is_file() and reference_path.suffix.lower()=='.smd',
            'Choose the REF SMD used by the QC')
    original_bytes=reference_path.read_bytes()
    authored_rest=document.get('vtmb_cloth_pending_bind_pose')
    if authored_rest is not None:
        require(pose_proof.rest_digest(rig)==authored_rest,
                'Reference skeleton changed since cloth generation; recapture and regenerate cloth')
    parent=reference_path.parent
    stem=reference_path.stem
    with staging_directory(parent) as stage:
        if authored_rest is None:
            reference=pose_proof.prove(context,rig,reference_path,document,stage,
                                     verify_reference_geometry=False)
            published=document
        else:
            reference=smd.loads(original_bytes.decode('utf-8-sig'))
            published=export.finalize_bind_pose(document,reference)
            pose_proof.prove_live(context,rig,reference,stage)
        export_target(context,document)
        payload=export.match_existing(published,reference)
        require(reference_path.read_bytes()==original_bytes,'The selected REF SMD changed during validation')
        publish=stage/'publish'
        publish.mkdir()
        filename=stem+'.vcloth'
        (publish/filename).write_text(payload,encoding='utf-8',newline='\n')
        destination=parent/(stem+'_vtmb_cloth')
        suffix=2
        while destination.exists():
            destination=parent/f'{stem}_vtmb_cloth_{suffix}'
            suffix+=1
        os.rename(publish,destination)
    return destination/filename
