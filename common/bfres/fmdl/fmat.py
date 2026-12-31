import dataclasses
from typing import Optional, Any
import construct as cs
from construct_typed import DataclassMixin, csfield, DataclassStruct, csfield_noinit, csfield_const
from common.bfres.index import IndexGroup, make_index_group_struct
import struct

U8 = cs.Int8ub
U16 = cs.Int16ub
U32 = cs.Int32ub
S32 = cs.Int32sb
F32 = cs.Float32b

@dataclasses.dataclass
class RenderInfoParameter(DataclassMixin):
    _base: int = csfield_noinit(cs.Tell)
    array_length: int = csfield(U16)                # 0x00
    type: int = csfield(U8)                         # 0x02 (0: ivec2, 1: vec2, 2: str offset)
    _padding: bytes = csfield_noinit(cs.Padding(1)) # 0x03
    name_offset: int = csfield(S32)                 # 0x04
    array_data: Any = csfield(                      # 0x08
        cs.Switch(
            cs.this.type,
            {
                0: cs.Array(cs.this.array_length, S32[2]),   # Vector of 2 signed ints
                1: cs.Array(cs.this.array_length, F32[2]),   # Vector of 2 floats
                2: cs.Array(cs.this.array_length, S32),      # String offset
            },
        )
    )

RenderInfoParameterStruct = DataclassStruct(RenderInfoParameter)

GX2SamplerWord0 = cs.BitStruct(
    "_pad0" / cs.Padding(3),
    "depth_compare_func" / cs.BitsInteger(3),  # JJJ: GX2CompareFunction
    "_pad1" / cs.Padding(2),
    "border_type" / cs.BitsInteger(2),         # II:  GX2TexBorderType
    "aniso_ratio" / cs.BitsInteger(3),         # HHH: GX2TexAnisoRatio
    "mip_filter" / cs.BitsInteger(2),          # GG:  GX2TexMipFilterType
    "z_filter" / cs.BitsInteger(2),            # FF:  GX2TexZFilterType
    "_pad2" / cs.Padding(1),
    "xy_min_filter" / cs.BitsInteger(2),       # EE:  GX2TexXYFilterType
    "_pad3" / cs.Padding(1),
    "xy_mag_filter" / cs.BitsInteger(2),       # DD:  GX2TexXYFilterType
    "clamp_w" / cs.BitsInteger(3),             # CCC: GX2TexClamp
    "clamp_v" / cs.BitsInteger(3),             # BBB: GX2TexClamp
    "clamp_u" / cs.BitsInteger(3),             # AAA: GX2TexClamp
)

GX2SamplerWord1 = cs.BitStruct(
    "lod_bias" / cs.BitsInteger(12, signed=True),  # CCCCCCCCCCCC (divide by 64)
    "max_lod" / cs.BitsInteger(10),                # BBBBBBBBBB   (divide by 64)
    "min_lod" / cs.BitsInteger(10),                # AAAAAAAAAA   (divide by 64)
)

GX2SamplerWord2 = cs.BitStruct(
    "_pad0" / cs.Padding(1),
    "depth_compare_enable" / cs.Flag,              # A
    "_pad1" / cs.Padding(30),
)


@dataclasses.dataclass
class TextureSampler(DataclassMixin):
    _base: int = csfield_noinit(cs.Tell)
    gx2_word0: Any = csfield(GX2SamplerWord0)       # 0x00
    gx2_word1: Any = csfield(GX2SamplerWord1)       # 0x04
    gx2_word2: Any = csfield(GX2SamplerWord2)       # 0x08
    handle: int = csfield(U32)                      # 0x0C (runtime)
    name_offset: int = csfield(S32)                 # 0x10
    index: int = csfield(U8)                        # 0x14
    _padding: bytes = csfield_noinit(cs.Padding(3)) # 0x15

    name: str = csfield(cs.Pointer(
        cs.this._base + 0x10 + cs.this.name_offset,
        cs.CString("utf8")
    ))


TextureSamplerStruct = DataclassStruct(TextureSampler)

@dataclasses.dataclass
class MaterialParameter(DataclassMixin):
    _base: int = csfield_noinit(cs.Tell)
    type: int = csfield(U8)                                  # 0x00
    size: int = csfield(U8)                                  # 0x01
    data_offset: int = csfield(U16)                          # 0x02 (relative to mat_param_data)
    uniform_var_offset: int = csfield(S32)                   # 0x04 (-1)
    conv_callback_ptr: int = csfield(U32)                    # 0x08 (0)
    param_index: int = csfield(U16)                          # 0x0C
    param_index_dup: int = csfield(U16)                      # 0x0E
    name_offset: int = csfield(S32)                          # 0x10

    name: str | None = csfield(cs.If(
        cs.this.name_offset != 0,
        cs.Pointer(
            cs.this._base + 0x10 + cs.this.name_offset,
            cs.CString("utf8")
        )
    ))

    def read_value(self, mat_param_data: bytes):
        chunk = mat_param_data[self.data_offset : self.data_offset + self.size]
        if self.type == 12:  # float
            return struct.unpack(">f", chunk)[0]
        if self.type == 13:  # vec2
            return struct.unpack(">2f", chunk)
        if self.type == 14:  # vec3
            return struct.unpack(">3f", chunk)
        if self.type == 15:  # vec4
            return struct.unpack(">4f", chunk)
        return None


# Material Parameter Data (types 28-31)
@dataclasses.dataclass
class Srt2D(DataclassMixin):
    scale: list[float] = csfield(F32[2])                     # 0x00
    rotation: float = csfield(F32)                           # 0x08
    translation: list[float] = csfield(F32[2])               # 0x0C


@dataclasses.dataclass
class Srt3D(DataclassMixin):
    scale: list[float] = csfield(F32[3])                     # 0x00
    rotation: list[float] = csfield(F32[3])                  # 0x0C
    translation: list[float] = csfield(F32[3])               # 0x18


@dataclasses.dataclass
class TexSrt(DataclassMixin):
    mode: int = csfield(U32)                                 # 0x00 (0: Maya, 1: Max, 2: Softimage)
    scale: list[float] = csfield(F32[2])                     # 0x04
    rotation: float = csfield(F32)                           # 0x0C
    translation: list[float] = csfield(F32[2])               # 0x10


@dataclasses.dataclass
class TexSrtEx(DataclassMixin):
    mode: int = csfield(U32)                                 # 0x00
    scale: list[float] = csfield(F32[2])                     # 0x04
    rotation: float = csfield(F32)                           # 0x0C
    translation: list[float] = csfield(F32[2])               # 0x10
    matrix_ptr: int = csfield(U32)                           # 0x18 (runtime)


MaterialParameterStruct = DataclassStruct(MaterialParameter)

GX2PolygonControlReg = cs.BitStruct(
    "_pad0" / cs.Padding(18),
    "poly_offset_pt_line" / cs.Flag,           # I
    "poly_offset_back" / cs.Flag,              # H
    "poly_offset_front" / cs.Flag,             # G
    "poly_mode_back" / cs.BitsInteger(3),      # FFF: GX2PolygonMode
    "poly_mode_front" / cs.BitsInteger(3),     # EEE: GX2PolygonMode
    "poly_enable" / cs.BitsInteger(2),         # DD
    "front_face" / cs.Flag,                    # C:   GX2FrontFaceMode (0=CCW, 1=CW)
    "cull_back" / cs.Flag,                     # B
    "cull_front" / cs.Flag,                    # A
)

GX2DepthStencilControlReg = cs.BitStruct(
    "back_stencil_zfail" / cs.BitsInteger(3),  # MMM: GX2StencilFunction
    "back_stencil_zpass" / cs.BitsInteger(3),  # LLL: GX2StencilFunction
    "back_stencil_fail" / cs.BitsInteger(3),   # KKK: GX2StencilFunction
    "back_stencil_func" / cs.BitsInteger(3),   # JJJ: GX2CompareFunction
    "front_stencil_zfail" / cs.BitsInteger(3), # III: GX2StencilFunction
    "front_stencil_zpass" / cs.BitsInteger(3), # HHH: GX2StencilFunction
    "front_stencil_fail" / cs.BitsInteger(3),  # GGG: GX2StencilFunction
    "front_stencil_func" / cs.BitsInteger(3),  # FFF: GX2CompareFunction
    "back_stencil_write" / cs.Flag,            # E
    "depth_func" / cs.BitsInteger(3),          # DDD: GX2CompareFunction
    "_pad0" / cs.Padding(1),
    "depth_write_enable" / cs.Flag,            # C
    "depth_test_enable" / cs.Flag,             # B
    "stencil_test_enable" / cs.Flag,           # A
)

GX2AlphaTestReg = cs.BitStruct(
    "_pad0" / cs.Padding(28),
    "alpha_test_enable" / cs.Flag,             # B
    "alpha_func" / cs.BitsInteger(3),          # AAA: GX2CompareFunction
)

GX2ColorControlReg = cs.BitStruct(
    "_pad0" / cs.Padding(8),
    "logic_op" / cs.BitsInteger(8),            # DDDDDDDD: GX2LogicOp
    "blend_mask" / cs.BitsInteger(8),          # CCCCCCCC
    "_pad1" / cs.Padding(1),
    "special_op" / cs.BitsInteger(3),          # BBB
    "_pad2" / cs.Padding(3),
    "multiwrite_enable" / cs.Flag,             # A
)

GX2BlendControlFlags = cs.BitStruct(
    "_pad0" / cs.Padding(2),
    "separate_alpha_blend" / cs.Flag,          # G
    "alpha_dest_blend" / cs.BitsInteger(5),    # FFFFF: GX2BlendFunction
    "alpha_combine" / cs.BitsInteger(3),       # EEE:   GX2BlendCombine
    "alpha_src_blend" / cs.BitsInteger(5),     # DDDDD: GX2BlendFunction
    "_pad1" / cs.Padding(3),
    "color_dest_blend" / cs.BitsInteger(5),    # CCCCC: GX2BlendFunction
    "color_combine" / cs.BitsInteger(3),       # BBB:   GX2BlendCombine
    "color_src_blend" / cs.BitsInteger(5),     # AAAAA: GX2BlendFunction
)


@dataclasses.dataclass
class RenderState(DataclassMixin):
    _base: int = csfield_noinit(cs.Tell)
    flags: int = csfield(U32)                               # 0x00
    polygon_control: Any = csfield(GX2PolygonControlReg)    # 0x04
    depth_control: Any = csfield(GX2DepthStencilControlReg) # 0x08
    alpha_test_reg: Any = csfield(GX2AlphaTestReg)          # 0x0C
    alpha_test_ref: float = csfield(F32)                    # 0x10
    color_control: Any = csfield(GX2ColorControlReg)        # 0x14
    blend_target: int = csfield(U32)                        # 0x18
    blend_control: Any = csfield(GX2BlendControlFlags)      # 0x1C
    blend_color: list[float] = csfield(F32[4])              # 0x20

RenderStateStruct = DataclassStruct(RenderState)


@dataclasses.dataclass
class ShaderAssign(DataclassMixin):
    _base: int = csfield_noinit(cs.Tell)
    shader_archive_name_offset: int = csfield(S32)     # 0x00
    shading_model_name_offset: int = csfield(S32)      # 0x04
    revision: int = csfield(U32)                       # 0x08
    vertex_attr_assign_count: int = csfield(U8)        # 0x0C
    frag_attr_assign_count: int = csfield(U8)          # 0x0D
    param_count: int = csfield(U16)                    # 0x0E
    vertex_attr_assign_dict_offset: int = csfield(S32) # 0x10
    frag_attr_assign_dict_offset: int = csfield(S32)   # 0x14
    param_dict_offset: int = csfield(S32)              # 0x18

ShaderAssignStruct = DataclassStruct(ShaderAssign)

@dataclasses.dataclass
class TextureRef(DataclassMixin):
    _base: int = csfield_noinit(cs.Tell)
    name_offset: int = csfield(S32)                          # 0x00
    ftex_pointer: int = csfield(U32)                         # 0x04 (runtime, 0 in files)

    name: str | None = csfield(cs.If(
        cs.this.name_offset != 0,
        cs.Pointer(
            cs.this._base + 0x00 + cs.this.name_offset,
            cs.CString("utf8")
        )
    ))

TextureRefStruct = DataclassStruct(TextureRef)

@dataclasses.dataclass
class FMATHeader(DataclassMixin):
    _base: int = csfield_noinit(cs.Tell)
    magic: bytes = csfield_const(cs.Bytes(4), b"FMAT")       # 0x00
    name_offset: int = csfield(S32)                          # 0x04
    flags: int = csfield(U32)                                # 0x08 (bit 0 = visible)
    section_index: int = csfield(U16)                        # 0x0C
    render_info_count: int = csfield(U16)                    # 0x0E
    tex_ref_count: int = csfield(U8)                         # 0x10
    tex_sampler_count: int = csfield(U8)                     # 0x11
    mat_param_count: int = csfield(U16)                      # 0x12
    volatile_param_count: int = csfield(U16)                 # 0x14
    mat_param_data_length: int = csfield(U16)                # 0x16
    raw_param_data_length: int = csfield(U16)                # 0x18
    user_data_count: int = csfield(U16)                      # 0x1A
    render_info_dict_offset: int = csfield(S32)              # 0x1C
    render_state_offset: int = csfield(S32)                  # 0x20
    shader_assign_offset: int = csfield(S32)                 # 0x24
    tex_ref_array_offset: int = csfield(S32)                 # 0x28
    tex_sampler_array_offset: int = csfield(S32)             # 0x2C
    tex_sampler_dict_offset: int = csfield(S32)              # 0x30
    mat_param_array_offset: int = csfield(S32)               # 0x34
    mat_param_dict_offset: int = csfield(S32)                # 0x38
    mat_param_data_offset: int = csfield(S32)                # 0x3C
    user_data_dict_offset: int = csfield(S32)                # 0x40
    volatile_flags_offset: int = csfield(S32)                # 0x44
    user_pointer: int = csfield(S32)                         # 0x48

    name: str = csfield(cs.Pointer(
        cs.this._base + 0x04 + cs.this.name_offset,
        cs.CString("utf8")
    ))

    render_info_dict: Optional[IndexGroup[RenderInfoParameter]] = csfield(cs.If(
        cs.this.render_info_dict_offset != 0,
        cs.Pointer(
            cs.this._base + 0x1C + cs.this.render_info_dict_offset,
            make_index_group_struct(RenderInfoParameter)
        )
    ))

    render_state: RenderState = csfield(cs.Pointer(
        cs.this._base + 0x20 + cs.this.render_state_offset,
        DataclassStruct(RenderState)
    ))

    shader_assign: ShaderAssign = csfield(cs.Pointer(
        cs.this._base + 0x24 + cs.this.shader_assign_offset,
        DataclassStruct(ShaderAssign)
    ))

    tex_samplers: list[TextureSampler] = csfield(cs.Pointer(
        cs.this._base + 0x2C + cs.this.tex_sampler_array_offset,
        cs.Array(
            cs.this.tex_sampler_count,
            DataclassStruct(TextureSampler)
        )
    ))

    tex_sampler_dict: Optional[IndexGroup[TextureSampler]] = csfield(cs.If(
        cs.this.tex_sampler_dict_offset != 0,
        cs.Pointer(
            cs.this._base + 0x30 + cs.this.tex_sampler_dict_offset,
            make_index_group_struct(TextureSampler)
        )
    ))

    mat_params: list[MaterialParameter] = csfield(cs.Pointer(
        cs.this._base + 0x34 + cs.this.mat_param_array_offset,
        cs.Array(
            cs.this.mat_param_count,
            DataclassStruct(MaterialParameter)
        )
    ))

    mat_param_dict: Optional[IndexGroup[MaterialParameter]] = csfield(cs.If(
        cs.this.mat_param_dict_offset != 0,
        cs.Pointer(
            cs.this._base + 0x38 + cs.this.mat_param_dict_offset,
            make_index_group_struct(MaterialParameter)
        )
    ))

    mat_param_data: bytes = csfield(cs.Pointer(
        cs.this._base + 0x3C + cs.this.mat_param_data_offset,
        cs.Bytes(cs.this.mat_param_data_length)
    ))

    tex_refs: list[TextureRef] = csfield(cs.If(
        cs.this.tex_ref_array_offset != 0,
        cs.Pointer(
            cs.this._base + 0x28 + cs.this.tex_ref_array_offset,
            cs.Array(
                cs.this.tex_ref_count,
                DataclassStruct(TextureRef)
            )
        )
    ))

    # volatile_flags

FMATHeaderStruct = DataclassStruct(FMATHeader)