# Add a simulated dress to an existing VTMB model

This walkthrough adds a dress to the female Malkavian armor 3 model in
*Vampire: The Masquerade – Bloodlines*. The fitted upper part follows the
skeleton. The skirt moves below the waist seam, and two thigh capsules give
it collision surfaces to move around.

> The example was built and tested in VTMB. In-game skirt movement was
> confirmed after enabling the cloth flag in the QC.

## 1. Install the tools

Use **Blender 5.0 or later**, **Blender Source Tools**, **VTMB Cloth 0.10.4**,
**[Crowbar-VTMB v0.74-vtmb.6](https://github.com/robsonner/Crowbar-VTMB/releases/tag/v0.74-vtmb.6)**,
and **[studiomdl-vtmb 0.2.5](https://github.com/robsonner/studiomdl-vtmb/releases/tag/studiomdl-vtmb_0.2.5_win32)** with
VCLOTH v1 and capsule-helper support. The project's development setup used
Blender 5.2.1 and Source Tools 3.4.3.

1. Download the installable ZIP from the [Blender Source Tools project
   page](https://developer.valvesoftware.com/wiki/Blender_Source_Tools).
   For VTMB Cloth, use the installable `vtmb_cloth-0.10.4.zip` from the
   add-on build or the [VTMB Cloth releases page](https://github.com/robsonner/vtmb-cloth/releases)
   if that version is listed there.
2. In Blender, open **Edit → Preferences → Add-ons** and select
   **Install from Disk** from the menu. Install each ZIP and enable both
   add-ons. Restart Blender if upgrading VTMB Cloth.
3. In the 3D Viewport, press **N** to open the sidebar and find the
   **VTMB Cloth** tab. Confirm that Source Tools adds **Source Engine**
   to Blender's import and export menus.
4. Locate `CrowbarVTMB.exe` and `studiomdl_vtmb.exe` from your VTMB
   modding toolchain (for example, under `SDKBinaries` in an SDK layout).

![Blender Preferences with Blender Source Tools and VTMB Cloth enabled](images/malkavian-dress/01-installed-addons.png)

*Both add-ons are enabled in **Preferences → Add-ons**.*

## 2. Decompile the model and import the QC

Extract the original `malk_girl_armor_3.mdl` and its companion VTX and PHY
files from the game (`models/character/pc/female/malkavian/armor3/`) into a
working folder, for example `F:\VTMB-Work\malk_girl_armor_3`.

In **Crowbar-VTMB v0.74-vtmb.6**, open the
**Decompile** tab, select `malk_girl_armor_3.mdl` and an output folder,
then click **Decompile**. The decompile log identifies the **MDL v2531**
format and lists the written sources.

![Crowbar-VTMB decompilation of the female Malkavian armor 3 model](images/malkavian-dress/03-crowbar-decompile.png)

*Decompile the original model and keep the exported QC and companion sources together.*

Keep the following together in the working source project:

- `malk_girl_armor_3.qc`, which declares the render model and its sources.
- `malk_girl_armor_3_REF.smd`, the reference render mesh and skeleton.
- `malk_girl_armor_3_physics.smd`, the ragdoll collision source.
- The animation folder and companion files from the decompile.

In a new Blender scene, choose **File → Import → Source Engine**, select
`malk_girl_armor_3.qc`, and import it. Use **Z** as the up axis. Save the
scene as a new `.blend` in the working folder. In the Outliner, identify the
armature and its render mesh, usually named from the REF SMD. If the physics
mesh was imported, hide it while working on the dress. On the armature's
data properties, choose **Pose → Rest Position**.

Keep the original reference axes, origin, scale and real armature. If the
REF has shape keys, work with **Basis** active and keep the other key
values at zero. This workflow uses one triangulated render REF object with
its Armature modifier. Model the dress separately if that makes editing
easier, then incorporate it into that REF before generating cloth.

![Imported female Malkavian in Blender with the armature set to Rest Position](images/malkavian-dress/04-imported-reference.png)

*The imported REF before adding the dress. The armature's **Rest Position**
is selected in the properties on the right.*

## 3. Model, unwrap and weight the dress

Build the garment around the rest-pose character. For a first pass, make
a short fitted upper section and a flared skirt with an open hem. Leave
clearance around both legs and give the skirt several rows of faces between
the waist and hem so it can bend.

1. Start with a **Mesh → Circle** at the waist. In Edit Mode, scale it to
   fit, then extrude and scale successive rows to form the skirt. Select
   the original waist loop again and extrude upward to form the fitted
   upper section. Use the **same waist vertices** for both sections.
   That shared row will become the automatic attachment boundary. The
   dress can remain disconnected from the body surface itself.
2. In face selection, inspect the garment from the front and side. Move
   individual vertices as needed for clearance, and recalculate the
   normals outward with **Shift+N**. Use a single surface for the
   simulated skirt.
3. Mark a UV seam down the back if needed and unwrap the dress. Keep the
   render REF's UV layer active when incorporating the garment. If joining
   separate objects, give their garment and render UV layers the same name
   before the join. Reuse the existing `malkFA3body` material and place
   the garment UV islands over a suitable clothing area of its texture. Inspect the
   result in a textured view before generating cloth. The SMD uses the
   material name, and VTMB looks for the material under the existing
   `$CDMaterials` paths.
4. Incorporate the dress into the REF. If it is a separate object, select
   the dress, then select the REF last so it is active, and use **Ctrl+J**.
   Use the original REF object and its Armature modifier for the result.
   Check the UVs and material assignment after joining. If the imported
   REF has shape keys, inspect the new geometry with **Basis** active.
5. Select only the new dress vertices in Edit Mode. Assign them to the
   existing `Bip01 Pelvis` group at weight **1.000** for this simple
   waist-mounted dress. Check that the new vertices have a valid group
   assignment and that the original body weights are intact. The fitted
   section and waist will follow this weight in game.
6. Select the dress faces and triangulate them with **Ctrl+T**. Confirm
   that the complete REF consists of triangles, that the dress has no
   doubled faces, and that the upper section and skirt share the waist
   vertices.

![Dress triangles selected in Blender with the Bip01 Pelvis group and weight 1.000 shown](images/malkavian-dress/05-dress-topology.png)

*The fitted upper section and the flared skirt share a row at the waist.
The dress is assigned to **Bip01 Pelvis** at weight **1.000**.*

![The selected dress UVs on the armor texture atlas and Bip01 Pelvis at weight 1.000](images/malkavian-dress/06-dress-uv-weights.png)

*The dress UV island is highlighted over the upper-left fabric area of the
existing armor texture.*

## 4. Generate the skirt simulation

1. Select the REF and enter Edit Mode. Switch to face selection with **3**
   on the main keyboard. Deselect all faces and select the skirt below the
   waist seam. Leave the body and the fitted upper section unselected.
   Use **Alt+Z** for X-ray selection when you need the back faces too.
2. In the VTMB Cloth sidebar, choose **Task → Create New Cloth**, then
   click **Capture Surface**. Check the captured triangle count and the
   number of **automatic anchors**. Every vertex shared by a selected
   skirt face and an unselected upper-dress face is anchored.
3. For this dress, use the automatic waist anchors. To add another
   attachment point, switch to vertex selection with **1**, select the
   additional point and click **Add Attachment Points**. Leave free
   points below the waist.
4. Click **Finish Selection**, then **Generate Cloth**. The add-on builds
   the cloth from the mesh and rest rig in Blender. Keep the default
   generation parameters for the first in-game test.
5. Enable **Show Cloth Structure**. Blue points are attached and orange
   points are free. Green lines show springs. The yellow point and pink
   line highlight the active node and spring in **Advanced / Diagnostics**.
   This view shows the structure in the reference pose. You will check
   motion in the game.

The tutorial mesh had **336 skirt triangles**. VTMB Cloth generated
**24 automatic waist anchors**, **168 free nodes**, and **1,008 springs**.
Your counts will depend on the mesh.

![VTMB Cloth shows 336 captured skirt triangles and 24 automatic waist anchors](images/malkavian-dress/07-captured-skirt.png)

*The skirt selection ends at the waist. **Finish Selection** exits Edit Mode
and enables **Generate Cloth**.*

![The blue waist anchors and free orange nodes alongside the cloth display and export controls](images/malkavian-dress/08-cloth-structure.png)

*The generated cloth structure and the paired export button.*

## 5. Build and export collision capsules

This project already has a ragdoll **physics SMD**. Keep that source for
`$CollisionJoints` and create a separate helper object for cloth collisions.
Start with one round capsule on each thigh.

### Make a rounded capsule in Blender

1. In Object Mode, add a **UV Sphere** as a separate mesh. Use an even ring
   count so there is an equator loop. Leave the sphere upright along Z
   while shaping it, and distinguish it from the render REF in the
   Outliner.
2. Enter Edit Mode, switch to face selection, and look at the sphere from
   the front with X-ray on. Deselect all faces and box-select the faces
   whose centers are above the equator. Press **Y** to split the selected
   hemisphere along the equator, then **G**, **Z** to move it upward.
   You should see two facing open equator rings of equal radius.
3. Deselect the faces, switch to edge selection, and use **Select →
   Select All by Trait → Non-Manifold** to select the two open rings.
   Use **Bridge Edge Loops** to make the straight middle section. Select
   all and use **Shift+N** to recalculate normals outward. A second
   non-manifold selection should find no open edges.
4. In Edit Mode, uniformly scale, rotate and move the capsule onto the
   left thigh. Align the straight axis with the thigh. Keep the capsule
   close to the leg surface, and check that the resting skirt starts
   outside the capsule.

### Set the material and bone binding

1. Name the helper object `malk_girl_armor_3_REF_CAPSULES`. Give it an
   Armature modifier pointing to the same rig as the render REF. In
   Edit Mode, assign the complete left capsule its own material named
   `__vtmb_capsule_0000` and assign every vertex to `Bip01 L Thigh` at
   weight **1.000**.
2. Duplicate the left capsule in Edit Mode and move and rotate it to fit
   the right thigh. Assign the copy a new material named
   `__vtmb_capsule_0001`. With only the copy selected, remove its inherited
   membership from `Bip01 L Thigh`, then assign `Bip01 R Thigh` at
   weight **1.000**. Use **Remove** on the selected vertices so the left
   capsule retains its group.
3. Inspect both capsules from the front and side. Each should be a closed,
   round surface with two distinct ends, its own numbered material, and
   one full-weight bone binding. Shape in Edit Mode and use uniform
   scaling to preserve the round cross-section. Blender Source Tools
   triangulates quads on SMD export, so you do not need to triangulate the
   capsules manually.
4. Keep the rig in **Rest Position**. Return to Object Mode and open
   **Properties → Scene Properties → Source Engine Export** in **Blender
   Source Tools**. Set the output format to **SMD** and the up axis to
   **Z**, then select the helper's export entry. Export the complete
   capsule helper as `malk_girl_armor_3_REF_CAPSULES.smd`, then put that
   file beside the working QC. Use the helper entry on its own if a
   collection groups it with other exportable objects.

See the [capsule guide](../vtmb_cloth/CAPSULES.md) for shape rules and
compiler diagnostics.

![The two open equator loops before bridging](images/malkavian-dress/09a-capsule-open-equators.png)

![The finished capsules with straight middle sections and rounded ends](images/malkavian-dress/09b-closed-capsules.png)

![The two thigh capsules shown through the dress from the front](images/malkavian-dress/10a-capsules-front.png)

![A side view of the two thigh capsules in Rest Position](images/malkavian-dress/10b-capsules-side.png)

*The capsules follow the angle of the thighs. The numbered materials in
the Properties editor identify the two independent surfaces.*

## 6. Export the render sources and wire up the QC

1. In Object Mode, click **Export REF SMD + VCLOTH** in the VTMB Cloth
   panel. Choose an output directory. The add-on creates a new
   `<REF-stem>_vtmb_sources` folder containing the paired `.smd`, `.vcloth`,
   and `export-report.json`.
2. Keep the SMD and VCLOTH from that same export. For this walkthrough,
   copy them beside the working QC as `malk_girl_armor_3_REF.smd` and
   `malk_girl_armor_3_REF.vcloth`. Keep the original decompile as a backup.
   If the add-on used a different object stem,
   rename the two copied files together to match the names used below.
3. Open `malk_girl_armor_3.qc` in a text editor. The existing
   `$Model "girl" "malk_girl_armor_3_REF.smd"` declaration already points
   at the updated REF. Keep its eyeball entries. Immediately after the
   closing brace of that `$Model` block, add these top-level declarations:

```qc
$Cloth "malkavian_dress"
{
    model "malk_girl_armor_3_REF.smd"
    source "malk_girl_armor_3_REF.vcloth"
}

$Body "__vtmb_cloth_capsules" "malk_girl_armor_3_REF_CAPSULES.smd" model "malk_girl_armor_3_REF.smd"
```

The `$Cloth` label describes the setup. The `model` and `source` lines
bind the render REF and its sidecar. The reserved `$Body` supplies the
separate capsule helper to that same render model. Keep
`$CollisionJoints "malk_girl_armor_3_physics.smd"` for ragdoll collision.
Keep the original material paths, sequences and include-model entries.

4. **Enable cloth in the model header.** Find the existing `$Flags 256`
   line later in this QC and replace it with:

```qc
$Flags 1280
```

### Calculate `$Flags` for another model

`$Flags` is a bitmask in the MDL header. Each bit controls a separate
model property. VTMB creates the cloth simulation at runtime when bit
`0x400` (decimal `1024`) is set. Without that bit, the compiled dress can
appear in game and stay rigid even when the MDL and VTX contain cloth data.

Read the current `$Flags` value from your QC. Use `0` if the line is
absent. Combine that value with `0x400` using **bitwise OR** to set the
cloth bit and preserve all other bits. In PowerShell, `-bor` performs
this operation:

```powershell
$currentFlags = 256    # Use the value from your own QC, such as 0x100 or 256
$currentFlags -bor 0x400
```

Write the result on the existing `$Flags` line, or add a top-level
`$Flags` line if the QC did not have one. Use the decimal result as
shown here. If the cloth bit is already set, the result stays the same.

| Original `$Flags` | Calculation | Updated QC line |
| --- | --- | --- |
| Absent or `0` | `0x000 OR 0x400 = 0x400` | `$Flags 1024` |
| `8` (`0x008`) | `0x008 OR 0x400 = 0x408` | `$Flags 1032` |
| `256` (`0x100`), the female-model flag in this example | `0x100 OR 0x400 = 0x500` | `$Flags 1280` |
| `1280` (`0x500`), with cloth already enabled | `0x500 OR 0x400 = 0x500` | `$Flags 1280` |

The working directory should now contain at least these files and the
original animation sources:

| File | Used for |
| --- | --- |
| `malk_girl_armor_3.qc` | Model build instructions |
| `malk_girl_armor_3_REF.smd` | Render mesh with the new dress |
| `malk_girl_armor_3_REF.vcloth` | Skirt simulation and REF bindings |
| `malk_girl_armor_3_REF_CAPSULES.smd` | Thigh collisions for cloth |
| `malk_girl_armor_3_physics.smd` | Existing ragdoll collision |

![Blender File Browser showing the matched REF and VCLOTH, the separate capsule SMD, and the export report](images/malkavian-dress/11a-blender-exports.png)

## 7. Validate, compile and test in VTMB

Use a test game or mod folder with the assets needed to load the original
model. The QC's `$ModelName` targets the original female Malkavian armor 3
slot, so back up any loose files at that model path before compiling into
the folder.

Open PowerShell and replace the example compiler, game and QC paths with
the paths for your own installation:

```powershell
& 'C:\VTMB-Tools\studiomdl_vtmb.exe' -vtmb -vclothvalidate -game 'C:\Games\VtMB-Test\Unofficial_Patch' 'F:\VTMB-Work\malk_girl_armor_3\malk_girl_armor_3.qc'
```

`-vclothvalidate` checks the cloth input and its reference binding without
writing an MDL or VTX. If validation succeeds, run the normal build:

```powershell
& 'C:\VTMB-Tools\studiomdl_vtmb.exe' -vtmb -game 'C:\Games\VtMB-Test\Unofficial_Patch' 'F:\VTMB-Work\malk_girl_armor_3\malk_girl_armor_3.qc'
```

The output follows `$ModelName` under the selected game directory:

```text
models/character/pc/female/malkavian/armor3/malk_girl_armor_3.mdl
```

Use the newly generated companion files from the same build. Launch the
test game with the chosen mod and load a female Malkavian wearing armor 3.
Use a third-person view and check the dress in this order:

1. Stand still and inspect the waist seam. The top should follow the body
   and the skirt should hang below the waist.
2. Walk, run, turn sharply and stop. Look for a stable waist and continued
   movement of the lower skirt as the character changes direction.
3. Watch both thighs from the side and rear. If the skirt clips into a
   thigh or is pushed too far away, adjust the relevant capsule in
   Rest Position, re-export the helper and recompile.

### Troubleshooting

| Symptom | What to check |
| --- | --- |
| The add-on reports zero automatic anchors | Check that the skirt and rigid upper section share actual waist vertices. If the skirt is intentionally a separate surface, select and set the waist anchors manually. |
| Capture rejects the REF | Check for non-triangular faces, missing UVs or materials, extra modifiers, or dress vertices with missing or excessive bone influences. |
| The compiler rejects the REF/VCLOTH match | Copy both files from one paired export and check the QC filenames. Export the pair again after editing the render mesh. |
| The capsule helper is rejected | Check that each capsule is closed, round and assigned its own numbered material and one full-weight thigh bone. Confirm it was exported in Rest Position from the same rig. |
| The original outfit appears in game | Check the active mod, character armor slot, and the path and timestamps of the compiled MDL and its companion files. |
| The skirt is visible but still rigid | First check that the QC enables the `0x400` cloth flag. This example needs `$Flags 1280`. Recompile and restart VTMB after changing it. Then check the free nodes, `$Cloth` binding, and matching MDL and VTX files. |
