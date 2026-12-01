"""终版武器基础款筛选。内嵌同目录 weapon_filter.as 的 ASC 编译产物，客户端运行时无需编译器。"""
from __future__ import annotations

import base64
import zlib


# ASC 1.0 build 5:538407228468，使用 -AS3 -strict -optimize、Flash Player 10.3 和终版电影声明编译。两个页面的显示逻辑由 AS 源维护。
_COMPILED_FILTER = (
    b'c-mc7U2GKB6~6b*%-*^C?_Jycg<xP~Fl?~F2}#Hwwqb0D`3c651Qv4V&pR-?vz?i>ar$DVAmynqm1rY1YIuv3pH|9K`cOscL'
    b')AX9wiI3}RYFRuzVxZ@?m08Iacax=o^$TG=l45zTqef|{QSINb;HnU$5&;z;KY?BM|OhtZP)W-Cp;#j+HtbK8ONPdqodLeOy'
    b'`&tv_>c9#z#+#jh!4dyP)T_GndRejumG*5-pXw9b1BQ;Zi5|f_B6gy~s0tCm%UJXgT&78B6BbTl}Pq91%JlUoOKfEm&$hVb='
    b'A+D4q_3ZYLKxR?xN+y7WwJAXVskQ=QJ76Q7HnR-`$L;9pPe2B8+kGIrF(z_Yc9FqF#~uw%(sjh8!)0-5I1Yz^7+{N<ffMz?K'
    b'Y#8W}5g=;&O9)yy!0z1IGL71CPU7c&Yf!dZWNAsoW_}pnr$j}xjx-7#uDy60`Zt`lU8#VjE2-fI&a<)+(H44JG^y7ms{{4$D'
    b'e*E1Z|Mh6)pI`lnciU0ZbK{Kfv=`!L9ttWihryy}J7K=HJZFW0@6UQstX`0DvkaZXa3T5GL|<un?Q*oGG~;*+&A1pkZs<hKY'
    b'hKiqepJ{j|GBp9+~dJ!G>+5GTC#0>;M0lnCNu{;+g&S;cqb(kuN`Y1Ueh;?WKi#%t>TtVZK3D<Y+y;>`^cG(JwKZivI|tC`y'
    b'29H9LxqwPB;bkGFP01v-dg!w{F~wjvYAkbmg~CS3Y~X@|&kCpEi#21R$29AHFg6;%kkgBU;q)y*P8R+cKRnGZ%+|oivIwS!X'
    b'f6Z8c?k!PyzK(`wHpfns+Pxm^vNR<P)tMZ{pF4t6?~O*K8=78jt}&Xn(U3a&4s<}urg5TRvsk(xA;A<?0!W-uAtOK}o4p}}@'
    b'Jf@pjvZSjS`b_Swmu(TD!x%P}Bp_N7H`yfsl1s9;2F%C|Y^8jO)rEQ}Swj`o55I+gG3L#lCw6{ky&|1DA!@EwL6bnHCwxc2f'
    b'1Z_+%BO<pDG#z?&CEA!C9LuS06bG%+HWSx8XDMwQlw&FCpAFz0=*C;A;JMyfPQB;A4@QTk5R`M<Ay(RWX{G>I3qiQdK>-y3R'
    b'bESm%Oag~ptNWy2<?g$I-t5eyIm0Yrcx@I+n9BFk1lIVo*g%NYk3xDQe1%piCxI14P0=7R;HPZLN=WZ)aZ-4rnM2#9KIJ3t*'
    b'dteudQ!N3(qt>C+ZI!eD&;~%y6kCW2*_xN~KYLdrkRd5crO4=QK8`>`-)d@VUV^2QLg>9=tUeFqJYzZ3{{{(?o^}PK8c|pdw'
    b'2}j*2`L1uBYEl&C0E(MP#b;YyV&{hSSOHptZ-Vkg}L;@w=^!`WW(JkSTYdXOtMuD-z4L!2EJRVqfPI08<NiaM+>iepraQZYu'
    b'wKF}|6rNouvTsgs&ajv|?m6y3P#@R`(yuy`Nx$+uUPI2XRv7hqH8=Sqx)wel2&DBY+p5g2)XNH&tJLklCD&C=-&vN~ec$bPR'
    b'RLoIvm5O;Pu2FFvblwy1Q}F>6H>kKtxoB{4TYN}`q{5`aqQVB9rtqk^L&aSxd@5R$XWODf#m}e+sfelQQn3hXOI*1pmLZ*wI'
    b'9ulIW{y^v!juZDRu#s^8B++YPACNUaUjQ$2Mxj)9x>2U2uJO^cPAzkUCHJ0@I#0KA4ZzZ`t&XE{kDFCp5~Y6L}mw_)I2(+?x'
    b'AOtz4R<=QiD#>X_6zV#>8Lg<FV^Uei(CTuSFgB^{Go&Sc@eza}}T!pcGgAc=5<$UzU)Ogw-A<yhwTGW*#n9C?V5$m<n7jb>x'
    b'PnNN!}4HJ7aUWGxs)Wu#mn<nh?**azgulQCtluGH4c2R1|$L?HRtQfmbD#E39eT?G}8qKQLN?9n0b|E#Z1Gkb;JhY;*v(O<)'
    b'+ln7;{3}qvIL}5@G&O}ecbS)L~9fHgtz8YzXWX&dPAw4LjTWO;#t5}aUEW|akQf;XYohNXtrA5L(jD89SnT-QpBNiO`nUAeZ'
    b'`6R^cP%~p{2UC~64wb9q(#q-XKz-Mji<L4V!0|+qta9)~M(g|Y`nsOcwe9x)_W$-8J5b-)K_d*`FVx64*qVIm0Phvt!NrP7N'
    b'coqEmqauy2b1u5dY&fj7avyoP^Yoe-H8XrF1mGsMvJM@ViIHF%ZJ-AP;_@cOuZaVyr^~Tc%i;8J*y85*Y`K}q>QnL&a1|AbO'
    b'du8O>@L6jlJ$(<9RxgUayh*zWOj+oL7u}D6Ekv=@w*~EsrL3@Sz!g)*Va&qORUwK<6j})$*<+lI-`9LyuyIef(41p#i9CqJ_'
    b'6bl05<wCAk#0iM9P8N2t<aiHb<7@<4K!cMqlj@$-$ETYKR?!k}clK#XA~4<+>Bq%3$z$W1Ee9+5}NCB(O>BIYd(L9YSmYnwu'
    b'fLXbhTpTRz(XA;<Bndl*@K7;*t>V54KjgaruPqoirFZChtkHY&w>O`rM7l~Shf15Q%MoFeh#t3KRIMEq7LBu$DiDbvg%Or=R'
    b'l4s;3DU6d>NRg3ONr@4raLPV`H=^ghwo-kvimRn!!fWo335A4gBMaae0Wgn4q-$oz9W+&3ckLl$8~b&I6H;4`%J5D>182<4_'
    b'izbeJn)zG^$l}Xz|sc!Xr?jVbGb228{@0V{%8iKTGJ@I{&=i$%01OHUZ=(zr17TvW_@Ck))nI|_TY!rgrAzE#@jHGPr#L>mU'
    b'kwhsg2XHxP!)NDj}*G`y9?p6&w!y1401vDua9{ACJNCTPn`_6P&yrj@@1`u`zT|fgPp_1Gn1GF~=<=|2;)ATGAM!><uW~)`;'
    b'|yNrw@^0+5-WJ6R*YuRwb-&q>HHDvOlCWFxSVQNYGNw2?fmJ$HY7rZMGC8D|(+Q+mc(Ix<ZNSD+>))WkS%!0Yp5t$tDNUhB#'
    b'1T8&734c<ujQybIgrwPUm@yh+CIxJ^!Ifu)6sLDb2of?y~n9T(`vbu(=sctyD$VM<JT~R381)eVT+{^Wg#=F$GL?M(btHxXs'
    b'is1c}eW9iW)Nv8GWQPDYIVfcwxdJZ5p$Aq8iSl8q5BCZPs=dZl_v*J;F&!(`n0M#DU95aV3HU>crk;33yFK?BS~j!Bb%NG`c'
    b'n@HhH*@%5s^EPyUn74=IFWE>&K>%Cu>#*PGwZ&;!Vrq!8bdM*$%||jj1S26gQ8hXZkzDpJt#8}KY+N+Qr-CyqvU9}RCl*C3-'
    b'Fr%7jB4$6?lRhH+rUS+(28x)ZLqyaqV!|>NAB|b{l5jBiTsETk@7E-2Fh^Hv2x8w~=u_#KM@BhO7Z(63K0|;x-=D)JL$J=cO'
    b'twQw&QD&cNS1X5iZO$Z#lB6NIi=`0C;2ha30>vx*SRV0?%Ua9xlttW~*SidC62#hT0mugXHB36eFVso+JuMvA*39d8vG!(%J'
    b'e9~$1;7W1SG6>nTJ1tP-C4DE(D4uOGqx&vSNzAe_&V2rqNCxd{=QVRb{J|3GU<bP2*D3A'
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
