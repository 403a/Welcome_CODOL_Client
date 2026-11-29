"""终版武器基础款筛选。内嵌同目录 weapon_filter.as 的 ASC 编译产物，客户端运行时无需编译器。"""
from __future__ import annotations

import base64
import zlib


# ASC 1.0 build 5:538407228468，使用 -AS3 -strict -optimize、Flash Player 10.3 和终版电影声明编译。两个页面的显示逻辑由 AS 源维护。
_COMPILED_FILTER = (
    b'c-mc7O>7&-6`q-0a(4J9ij?HPIF=nowrt9h?Zo+W>{zl_lH<QvksZfjoY~!3ag!yN-CasnPeK|4J@ryRZGjevZvpbtBDwWY1'
    b'n8k?PnHDOmjVS0q(M=jr{2}~b}3mY3C_Ov=FR*4-Ym=HIDt>MXm`U<wd1#CxS-<7l9HXEeb@E;ScS)BR69WqHsiSS>iD>H0!'
    b'tmYgVy-@xl`jOCniphTV2re+SzN?hsut#9f_9ux*bP?bm3Yj_JVfA7rn@{d{u~)4_eB(AY;iqXPcjtkrJWm_;MLeWrC%)3Uj'
    b'U(M)7nQbUXP-*+JV$=)R|76RBd?o9cAtR6HB2R+LeT;NM8?24N<OWvukYz;iO^!%!|~!Hz9sJznl84KgjH*_yKD`OCYf%x>G'
    b'ph^K;93)glmJqRUl2Tp)_gD^jxx|(gff!>xamGPyee6HFOGIRuruFEiv`cl(Zw|KqNjhX{s1Z#9F+3S@@kAg7n`~Lpt|N7bI'
    b'-+%hYA0Djy^UFW+ZaZpvZk+X1dm(NXprG=47%X~@3X5BHn{7Ml9uKz6DAmr{vh8@FtfGPiRfQu?*N!9JNeRts#~BZg8CyoOs'
    b'5k5A_|UJ&xT&?gcHwehOW*scnvXp{m*n3CDl+_@JRb*_gC!MC!Kv&GwQ%uXXYl<y??uNC9e%R%+b1i(d$RKDCo8{c9OFq}ZD'
    b'ky}Gcoo`<Jf2>>iAxqz1nSAD$LHsA+$V=;X+O=#&_+eY%i$YK|3wdToNWWC6PPTP_=?ZbrBnV*^6R@4N7HGP0x446)2LL^1V'
    b'*c^<~sN?syRbtBfvElV*Z#1A1Wvlfk{Ty-^eT;*=wZ##d=)t^|%6jGDpHb_}!a86}|uCF%Phw!^^p;XpY`C=6#tc?-?hkdBi'
    b'?QwHKkp;jRrTZYcgNCsQWS7i8+ijzVi?7&)7f@w@_OfDmc3a#bT-*o6Xm8b`JoTRC46bG%o9VTviYAJ0Rlwv6wxE#RfcH`|d'
    b'aNlSxr{4462ctt%WuWJFf~&80IZOef7J_h@g90i7p1hU}mqj|7KxLw(Aap8rs6cgRc6%W3Eu~a4*BeiIk1l7HJST4Q*79W>B'
    b'XI*ZBz7Q|Hg7=%t!y)?X)Y}?YV=24%kD)qha(=*y8dC{wT&%l@u`NVqJdE1Mdkcx?D|?VwwutsR2mg_)|5{Mfv;pcpJ7AVF3'
    b'r$~o*8<1XlCfmp?8Knrc<WrO+hJV8Ih%eQ(;gcsK`-~r=mbbk%|%(eN>dG=%-w(aIMO<0nP?F8{+ydv77D#@m`+U$Ju`IEYO'
    b'Fz{v6k8Tz{VHhdDbUs#J_pag>S!uv_9<AJ>j?t<JSEt{vyvIM<GHHo>(MTsz6NQ(SvN9E6Bo<m@!hzQoxpTz{3b*SP*V*Uxe'
    b'G250BRB$&D&E>dAq&ZoI?NnEDl3KdtWxJJcwD&7Kx8)A-%x2c$?;wI(d78ke0yHwnv;yo%FRJ;#5mawUCs8Ce6R4h=QYl;u4'
    b'_=pOhiZ&Gi6&+Cf3D-gqK~ynk5ob5^w8Au|RamvEF*e4SMrienMt~m!atwLUAdKM_13is!)K==u8O_l0`2u_h(csNRb2*ou1'
    b'>fh4dHM#QrRTG|=w!yGQ~Ex7LEBF+GK-q@ES)BKqGy=+D}6X|>*%8iMb}zX!PloQU12Sj(9G3<)_~Gn{o}=>i~Tu5MiVx(n('
    b'!j!nVVf*tWZLxaWfUTTpGxYNRgb#C2Kxe3&~nEOWJ6;NXWy9^@(@M(Z>_oenYEmmJjtr6ht8T*w$+V^~9*KbVCOfkfMphQtU'
    b'Gz@BeIWPBUkPegYvlzofr{ht@|ZBV{NX=_eY4(r_j|&0xB=4*3p4W)NSEv_!JzlC_v_lzR18$3kpi1#Xg+YD-sip1^h{tqw+'
    b'D4p7+0_BMEp*s$qmKen^w(-5$tR@TZqm-_MzC|M<+mdtPm>wCUftdt1>jwh02l|v`9nf^a-ZW>u5v(w(+{@-3>7wVh4XoPY5'
    b'#Txk<ds0Xp;JKnZv{=yzDgPqzl88p+P!c{*_tR|s(rTq2bsD?f-MC@yq1!uXw3HexB{3GiSl!Y5lDl^`^>QTfqSvw2#rlDCu'
    b'Rc6dKiJrpGUh%yuba=%QOt2X%@L0@_PhJdXX$8qyhiE=>LYM)UNaA%utuV!O^|7>Jf76Shi3RWcPI&ny2d~eoudp?%X^YYa^'
    b'FRY9>do9_|x6tL8xn@g{MW5Jt7h%`4q5;wSyo>jM5Q_ib(46P>&MwxgM2wYqD1EL$q2tBG}F#gfjr)+Ln-_5M<E7ry$N6*#y'
    b'LxJ3TD*ry%}DU)LW&Ex*x!(Ekn3Qa{4@dAJS82+^wKFwv{z2+1%qO0rdQlyF9l5rdIB5o7T8H8)1aNgjb;U}S<6$H)m%VuWd'
    b'&vY*4Suem2zs*l%kwe`j+_tb_vY(Zhn7g%Hi+#&$l2?%n-%DO|Aj_aO%gzR9ys&GPTn^74q9B9almHiG5AuI>~vbotaR|RbJ'
    b'$Okixu{D>QW3(~0o;)ASz<6ddl-+tb(Rk5)am_qU&6h~yW%uR!nMqpL%vad`N9zfHc9NQ}!iYTvSGHc>orI=0UW3IQGGC(-q'
    b'N=gaV9(OQ;ov_Y1Te2N$anJL1PrsS<Lo}hNm|1(+7BjrLj)DrW$7?L>jNBf+(zc#Q)Hs03}cj?fx>M=el3|?fIJp}%&fVu*U'
    b'0ZH&{@p$b;vI&i<H4+Be0Rxz{UZzk=&7M?!o$0<E(quJjcMAwr0LTN2dwl8r0-2)a3l7^KhFy-l)&Yy&G#Xw^1X~*nrCpetK'
    b'i_(j>vyAzpdV(nsVJE*EgQXz9;?!la3*Ow-Zz4O}g~=WT|KVn&9hQML!%%&xhY>a*sX)SRUd$K`eNN)m_Q1C)KPr`0oX5xC@'
    b'r0W*21V*$A$E~Vl7b{`VuBX&PND<G(@HLki>zr}JHSgyu3_u99Mm9HrQe`wJ%60c}?&ApD6t(^H5LF+)=01OtaJicBkc-|`1'
    b'$R83;B%GCZhre2^z?;a*xpONFaR{z4B&(QQuU64~o9x^uS*7H(1=rX8G6V5_h}-I`-~9rk<Y>3A{=rU0!qxm=I3ZRmaGy5j*'
    b'DS-FM_a-&+?$wj?MT<|w}e%8Z(02h<gJ8!N4{eT_aIQWt^UvCZDibcu`pJpai<1&NhG(eihJupO@9E-_b%PhWy2C9G6Q?yZy'
    b'qyn-><jKyA-Mk!Vj$Cm#bT^U*M%xMf_zkK7<CiF3JyJtx9Q$b(y!shAaTD%VNU<$%biZc+jYk(q2f%UPs2X*-G_M!`|3t9+#'
    b'owjaf?|BCPE2Ubx#37>Fka-qrovtd)To;--^Dz~m@}zkd%WrV05UT=n{7'
)


def build_filter_abc() -> bytes:
    """返回用于主电影 DoABC 标签的完整 AVM2 脚本。"""
    return zlib.decompress(base64.b85decode(_COMPILED_FILTER))


def replacements() -> list[tuple[int, bytes, bytes]]:
    """将两页现有列表调用交给同名包级函数，并额外传入拥有网格的页面。"""
    # 两个 ABC 已有 public::setItemsData。findpropstrict 在原视图的作用域链
    # 上解析同名包级函数；原视图只有 uiCppSetItems，没有 setItemsData。
    # 函数以 owner.myScrollGrid 转发到原网格，页面随后继续执行原 refresh。
    return [
        # MarketplaceBaseView.uiCppSetItems 为仓库换枪页提供实现，网格原收三个参数。
        (840053, b'\x04', b'\x05'),  # max_stack 为新增的 owner 参数增加一格。
        (840081, bytes.fromhex('d0 66 07'), bytes.fromhex('5d 31 d0')),
        (840089, b'\x03', b'\x04'),  # callproperty setItemsData argc
        # MarketplaceView.uiCppSetItems 另传分组标题开关及两个标题，沿用原取值。
        (3187603, b'\x07', b'\x08'),
        (3187723, b'\x9e', b'\xd9'),  # findpropstrict 的 QName 从网格改为桥接函数。
        (3187725, bytes.fromhex('66 9e 01'), bytes.fromhex('d0 02 02')),
        (3187739, b'\x06', b'\x07'),
        # 自定义分组另走 uiCppSetItemsCustom，先清除上一武器分类的选择和控件。
        (3187757, b'\x02', b'\x03'),
        (3187780, b'\x9e', b'\xdc'),
        (3187782, bytes.fromhex('66 9e 01'), bytes.fromhex('d0 02 02')),
        (3187789, b'\x01', b'\x02'),
    ]
