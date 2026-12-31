from trimesh.visual.material import SimpleMaterial
from PIL import Image
from common.bfres.fmdl.fmat import FMATHeader

def fmat_to_trimesh_material(fmat: FMATHeader, textures_bfres: Bfres | None = None) -> SimpleMaterial:
    is_visible = bool(fmat.flags & 1)
    poly = fmat.render_state.polygon_control
    double_sided = (not poly.cull_front) and (not poly.cull_back)

    albedo_image = None
    if textures_bfres and fmat.tex_samplers:
        for i, sampler in enumerate(fmat.tex_samplers):
            if i < len(fmat.tex_refs):
                if sampler.name == "_a0":
                    # this is what beautiful code looks like
                    tex_name = fmat.tex_refs[i].name
                    tex_raw = textures_bfres.decode_texture(tex_name)
                    if len(tex_raw) == 0:
                        continue

                    if len(tex_raw) != 1:
                        print(tex_name, len(tex_raw), fmat, textures_bfres.ftex())
                    
                    assert len(tex_raw) == 1
                    
                    albedo_image = Image.fromarray(
                                        tex_raw[0],
                                        mode="RGBA"
                                    )
                    if albedo_image is not None:
                        break
    
    return SimpleMaterial(
        name=fmat.name,
        image=albedo_image,
        diffuse = [255, 255, 255, 255]
    )