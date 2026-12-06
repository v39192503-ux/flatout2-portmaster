"""Exact shared FO2/UC vehicle tuning, addressed by FO2 car index and role.

Values are (PDB kind, tuple of little-endian 32-bit words).  records() returns
(index, role, stock, UC); part dictionaries contain only changed fields. Curve
names are dotted beneath FrontDifferential or RearDifferential. The active
nitro values here are database endpoints; the existing player multiplier must
remain downstream of this transfer. No UC-only keys are included.

extract() is a repeatable audit of the three decoded stock PDB files. It checks
whole-input hashes, field types/shapes/sizes, both UC copies and mapping. The
embedded snapshot lets the source transformer run without the private inputs.
"""
import base64
import hashlib
import json
from pathlib import Path
import struct
import zlib

HASHES = (
    '8cb91fd5f709aa082847e5821b239648ef636aea7805cb5cc897db71dbd503d2',
    'c53f135909b437b5d27cc6fb1f696c59e83c0d4c785cf7aeea0aff889910f54e',
    '36fae3a717f1f97f8fa8e2d8119fd7e7b7e58a1ad5fb7c9abb94d3bf8f7b7720',
)
PARTS = ('Engine', 'Gearbox', 'Tires', 'Body')
# Visual IDs are not driving settings. Body references are resolved separately.
EXCLUDE = {'Tires': {'MeshId', 'SkinId'}, 'Body': {'FrontDifferential', 'RearDifferential'}}
SIZES = {5: 4, 6: 4, 7: 4, 9: 8, 10: 12, 11: 16}

def _read(data):
    signature, version, count = struct.unpack_from('<4sII', data)
    assert (signature, version) == (b'PDB\x1a', 512)
    nodes = [struct.unpack_from('<IhhhHII', data, 12 + 20*i) for i in range(count)]
    def text(offset):
        assert 0 <= offset < len(data)
        return data[offset:data.index(b'\0', offset)].decode('ascii')
    def path(i):
        parent = nodes[i][1]
        if not parent: return ()
        assert 0 <= i + parent < i
        return path(i + parent) + (text(12 + 20*i + nodes[i][5]),)
    result = []
    for i, node in enumerate(nodes):
        offset = 12 + 20*i
        pos = offset + node[6]
        fields = {}
        for _ in range(node[4]):
            name, kind, size, shape, _pointer = struct.unpack_from('<IBHBI', data, pos)
            key = text(pos + name)
            assert key not in fields and pos + 12 + size <= len(data)
            fields[key] = (kind, shape, data[pos+12:pos+12+size])
            pos += 12 + size
        result.append(('.'.join(path(i)), fields))
    return result

def _ref(db, fields, name):
    kind, shape, raw = fields[name]
    assert (kind, shape, len(raw)) == (12, 0, 2)
    index, = struct.unpack('<H', raw)
    assert index < len(db)
    return db[index][1]

def _numeric(field):
    kind, shape, raw = field
    assert shape == 0 and kind in SIZES and len(raw) == SIZES[kind]
    return (kind, tuple(struct.unpack('<%dI' % (len(raw)//4), raw)))

def _resolved(db, path):
    bypath = {p: f for p, f in db}
    car = bypath[path]
    result = {}
    for part in PARTS:
        fields = _ref(db, car, part)
        result[part] = {n: _numeric(v) for n, v in fields.items()
                        if n not in EXCLUDE.get(part, ()) and n not in
                        ('SlideControlMultiplier', 'AntiSpinMultiplier', 'TurboSpinMultiplier')}
    body = _ref(db, car, 'Body')
    for axle in ('FrontDifferential', 'RearDifferential'):
        diff = _ref(db, body, axle)
        out = {}
        for name, value in diff.items():
            if name in ('Brake', 'Speed', 'Throttle'):
                curve = _ref(db, diff, name)
                assert set(curve) == {'Value'}
                kind, shape, raw = curve['Value']
                assert (kind, shape, len(raw)) == (7, 1, 84 if name == 'Speed' else 44)
                out[name + '.Value'] = (kind, tuple(struct.unpack('<%dI' % (len(raw)//4), raw)))
            else: out[name] = _numeric(value)
        result[axle] = out
    return result

def extract(paths):
    """Extract and validate a fresh snapshot from (FO2, UC, UC Zoom) PDB paths."""
    blobs = [Path(p).read_bytes() for p in paths]
    assert len(blobs) == 3 and tuple(hashlib.sha256(b).hexdigest() for b in blobs) == HASHES
    dbs = [_read(b) for b in blobs]
    fo, uc, zoom = dbs
    carfields = dict(fo)['FlatOut2.Cars']
    kind, shape, raw = carfields['Car']
    assert kind == 12 and len(raw) % 2 == 0
    refs = struct.unpack('<%dH' % (len(raw)//2), raw)
    ucpaths, zpaths = set(dict(uc)), set(dict(zoom))
    rows = []
    for index, ref in enumerate(refs):
        path = fo[ref][0]
        if not path.startswith(('Data.Cars.Beginner.', 'Data.Cars.Amateur.',
                                'Data.Cars.Professional.', 'Data.Cars.Bonus.', 'Data.Cars.Stunt.')):
            continue
        if path not in ucpaths: continue
        stock = _resolved(fo, path)
        for role in (1, 4):
            target = path if role == 1 else path.replace('Data.Cars.', 'Data.Cars.AI.', 1)
            if target not in ucpaths:
                assert target not in zpaths
                continue
            assert target in zpaths
            new = _resolved(uc, target)
            assert new == _resolved(zoom, target), (index, role, target)
            assert stock.keys() == new.keys()
            a, b = {}, {}
            for part in stock:
                assert stock[part].keys() == new[part].keys(), (path, part)
                before, after = {}, {}
                for key, value in stock[part].items():
                    other = new[part][key]
                    assert value[0] == other[0] and len(value[1]) == len(other[1]), (path, part, key)
                    if value != other:
                        before[key], after[key] = value, other
                if before: a[part], b[part] = before, after
            if a: rows.append((index, role, a, b))
    return rows

# Generated from the exact three validated PDBs above; no archives are required.
_BLOB = (
    'c-rlqTaV<pb;rNUJ{JOB4sUr|$8i!Mv5oa2F}&D^&P>}LWVUD1GXp0G_Pgisq7o&N64hN*t*Sb(AGjP<wMruY{E_GO!w>Ah5'
    'C8YgKR*5C!_(t8fB%2q{QmLbzkdJeZ;#L4{ruB6fB%C!{J^=k)^W$+z`0?JTgl+Z9}nZD!*$#kD;U>!9k<#!CD?G?_n)5s`|'
    'D%=omvQ|!gp%JtkW8%*A5p7P|g^Q_sN9<a7I{v;dhVk{}pdJ`$of@bm=aIFr3G`{Qm3ne}4M*-Mhz+kIxTZK74vg*E3)WZ$a'
    'YSG7w5?!NiY0{&M){pB^9Z6aV8MhHrAbo^$^J%be0o82<tMeTsAZTeV*QXZ=UT@uNmM#g%l2$)7b~@O~M~dWVn7<43i{$D@`'
    '1sMJ<+2fm4YOj*2Q>>WM|<45tvz#4y-QsDK#{asdi{YU@t>HT;9`3#T8N@=YT@-R02W&iN;>z8+boxUO|@Gh<PPhLvLBwiby'
    '<o6$*A3yu&_?zcXPhbA+;WPfn55|82Z(3*pEWXKy=hnad{^{}SPk2}FzJGrB@G)J1zd$M}xDJ2hSD)Vhum2n0KEHc-|M;uth'
    'yQxa2Bm+tis9?UA>qI94<A3gfBXl$o99m-fA#S3;pyG*E0~trC~$Dd|G@MU;dkK3`}%G&kgUS-iLa5(ulGN#xLjBODS^k!{W'
    'HQL`t<G7Up_wm%hT~8;PZ4`l$ZSO>zCs-INl|&Fdf40p8p_xzl<qAMuz6`(&-D#COA%8u3Vft|NQXuzW?g*aPU11KUU$j!~3'
    '0fv+&}=^}qh`=RZF_KR$i=@bJ;U#eaMFpW`1h`5y}p;;+x2zI^%k_;>&Q@Nu{TpL+Noz6P8@OevGSao?1hIj)s&;t&;5vcvS'
    'zaEJP0{5aRbO06Y?+w-@**Sq^=U9z2ITov!Alx&TER&fy|TjCsGuprq|4(~lR8<H&@h@fjI*{FLWYWuQer{<z$AE(aPT#;;4'
    'V}`SHCfQ|gO|q>}hO?Pum%TN~X42qQQ^~IM)+9SB&s?&L-nwL4{B0`yM9Fb&iP}(=Y-VuzfFRjPy;md~#fXCiTa)bk-|CXBw'
    '9}yd{j5s%<Td9{s;S)-<*g}opFp!^U6!121e--&2Ap|HG<A7+7Ki+?)O9&c-P!zT>9SNt3Fq-kgT?XbbVHX}U6*;kE~A!lhg'
    '_i7l#fk^?@OB9a(v;N`sGLejX?NJ_)Pdr_)Pdr_`Gj?&IC|eZh#9-_<U>lT+z|HgXJC-&R{t;36{?c%e?2T*`PS`_!e<Wh$b'
    'w9brxh$UgLj>5pCr~4K?Xq3xoU?-*ruSt)I{~D6jO|rt8Y9k-fdx2jx|g$u(FW)f15KywcQ^_q!xy5|t5ux^XIB@2b6n29Bb'
    'Qy9kGWPfbO;(p%+hL?SEZqFwaXL>r+quCx=;E_$oVi(3<immbDuOL>I>%VkhrVU0uattsz+e0cxmuY-7k#W$|hNLfoL-TdU$'
    'bM_RRS2_DgTqo!3=?fj^kDp37D8Vesc8)w8-%OZz-876MV9f$=HsKN%D8I-brt8rva+a^^m7=}pU+~M8gAnb2$tG1NLHBc<F'
    '&w$Da1f%jkV)H@saiP$@pMI?eB-cdYJ2t2?X`!}Rc&Xuh;d_BueM(SkeAwS6h3YnwB2ckf1-U5qMXFFI#4xAyOm;9+x_!Xys'
    'qtY=5BuSj?c3*{B8<3&PJDx1J@+kX}QAP`FsVrO~47H2apB=X#!~iX#!~iX#(jR0qN|-c08sfkS37c;mP)CvAM&yBb%M6N!Y'
    'v<o5j}iXN3=1*QHh9vWWr}R8XR_bGu;q^Gd7}HcQaZ!sdxt30I5blq;mwG9ye{063U6X&pQ?ygGqjhqQgAv<|%$Y*yOf+l3i'
    '6m%SBfE!{Gfoi*gkEPuJtFby)_{oAiU`G4{1rST!uZG-~%99kd7W>bXm720SUmRk93(5eWdrdTJm-VWILCwBwbwTal}5i%j>'
    '{Q$PW{brN~T<w|R%YdEELJm1=-UprLBx#{Zr$ShV)C4ovw7P@_6-ee<hq~A!p-KmuYe=ZE+9Za~-B6mxyaKoH%z9NBnrAzCX'
    'ws?wsJnK*i>b^)U1p>IMUVF!ZeH<)1evuKU!&=eS^Pe*FJRsLlV?6O&R#+Ows%3l8QC_q)Sp*r%UW8hh0<|xG{%n&E|%ywpR'
    '2=J=AJndh%<>Zi8F~ai8F~aw{hlcPC<z?i8HVFO!c%>nVOwcnVNg1O4)OI>EbgChsshY)sjSw^AzRHOQLbW3Pb)RZUL1rkt('
    'V;?tUAFp&@w5&k%^qU`MD~wg5FH(ch&GS~g0<a@>NCUyB%;>srxU(KS#OwMflF&5GWNt~mup2{zNUvbU~8K3+5Y#-Z6%BE#`'
    '!)|BY&;>9vI{UvJ4u;85L_l#Qd=YK|g1ICANPf#3}v?UR$UQKrRD<M$hLqQYU31ieL2sB~m#L`!lTjBikU_owC4@^sLCw6!v'
    '72hDYsd@EbVy|$Nk~n;f4i0jI^6n>9LVik^wx?Ge{k0&DMy#C@l56QHC=-Y>i86^Yi86^Yi89YenYWnB>ozI#+A|6)NMUS}-'
    '{pCk61sBCMr8|@W(fjX_Hc_+C5j<VSj(-oeJ<@0FB>A4Pd-3;YudvzkwdlNYD2ivaeKBTat42qF?J?$mEM|BTT7Isd6KNMci'
    'E_&iCo!R8nrV+469hbRd(TsR1?kbvxlQzDSYyWvDsA8M639YfP?XOw5FueZ(?*^Nwa@D4Y(${IG0iT2r`}EI=Oro>9laTDiN'
    '(Xmc{%^OK9ux4JVrqGEF=qxDPILxPcp-bJQgH)J!rp-na|uhW{ZziayDVDF$1TsjW*PCdRoTY_zrwAH&j47zK1MNvftI+HfJ'
    'N+qO|7@zDntA|;IGx+$5+LBbgqC6j|f-rwgD=iVG4GjnuP7k$9Ah%s`nOK_FzB2Ky$>vn6)zgtEGVnkv@Vnkv@Vnkv@VnkxZ'
    't3055Ga^jQULqV$KKDz6>V%c41P)li0=x;}a!Bo4l{e)8hk2AYl=il11Sh@E9Xr>|WlOZTr>v&d$9Ds`rUW9yABfA_T55eJy'
    '&%j}>leK>OSHjx7!qqwQ|r%rYnEt(;_ek;YKbm-EApl_K4@lU@>cfNtt!Y6NNtC)*^^qo&#JOVBQ}mm>!)i53flr!rYL>R$Q'
    '5O*EL<*HdQ`ibjMCQumV=FVX6`MOmpR<D$24PECb&9SdIuPpe1KxJp}e>OSJwY*oZ&`5au%v6FaDflIyXY%ZLS%ml|jJ`k9K'
    'HMhWt!<L4#rOCrZa9LPS?oVmvvysRC1Pk}{|k>bI>N6q&BKLMRY~5`+?j5`+?j5`<m^LZt$W&r94={0%|q>(4CT8aX?XyVr^'
    ';5pr%rPTiHIa&!qlhOXCy4+p=%OAlkd?-RI$gHg%?i<WQ@mUkooPRr~va;B6)hdj^Bvhd;mtty1C=&cAJ%8OH=XTn$Zmcq9='
    'dr&5P__CaFb|!pf@7%0288F%QwbEOfepCZsxeJM<j?Jd&2Ok6qsej>s?;iIpY(1SY^CQo`B*RcU^~LGgH}T5ZYnx7A&nh$@$'
    'JM!04dGu&`Mr8l4JCRxj2}E{HBF%r<FuHTBv>y+f!~MgZd<KzbgQ^QPAObY6u{D#5R#10t48R2D~&vtjxg#$i3*`lZArr8Ss'
    'EX!d_iLK?2~sK#(nW~%W4>RBqJa)A~GT}A~GT}A~GT}x_L6Xv63&_4%4ck$DV^s&k0fX=|v9mx|PyeG8BBfbTpolN{8b;txO'
    'X8n&U4xpMt=Dsncvo5L3%9J(^B^_UJVZl9n4lHT3h^_`CJ_I+tT5P}-2m=CKk*?~Zb`aN&3qprP4=AJ+Og#dc*`JTpUV&C$Z'
    '0L`;)!lcQxdeO2{pvP51<oJE$tYB5JkW;Ddx<x2L+?eex0e-euqO6wG^zw2_F<K}&50z^6$JZu?<W;+DJ*CNnCZgB-PK^-U)'
    ';6>0WDWVrgUoC?&0iN9sX?jlEh%$*Xi86^Yi86^Yi861UGH>iSE@R4V*`+BH;0u}3o-z}lQd|igZ6c_=dMRZ=uT!s-s31J%K'
    '~T=;uWndy4Oa@1-?(&!Ian4syi>of#8m|^#!sv;r9;?aVirzO>8*(zVzZNWE^<Y0P2@tDikXXC(Yq;mOKI28%FnpN*zC#Fk~'
    'nlDd`@ksK48W%cXl$JJilH<y;QR50a4FwL*3-}(JEv|WO@}js<SG0+L~r0hQr-QjKq-MUB>C97`SM?Ue7aQl|WQt>ttFtw|5'
    'z`ZzV@{!x~)zD<~2F@DRe+1XkQ+;EMJNV4X>{)SPiTGkrbZQuUOJ^DPkH65kTv65kTv65kTv65qZZ-`?73E!AzgFwMHIiqn~'
    'I_?Wu2l7fMu$b?BGB<eD^3m)vX!ravq44GTJXVhbU=B4B}ndfag-Ue3`T(7*g452q`9stfl2p5=o02I9yVHAM?1AID#0>k|B'
    'Rq3q=qfxklQ2zU~q!E?gSDK{qJPO82zu@l51E4cq_Dk`zVbWja&}xaZvnJ5as3>Rhnn318+A%S7OHON7cO_`al1||UQTCLsT'
    'TRe%REK%>(Pn~{d;`6_*Ugrey_K%Z)uHTN#->ai%HH}G)+ncp4Ov!jlWK(QQHONAKyHyeP=t3QWehHCPWY_g-Rp8iZw$g6gU'
    'B?F1kKzC1wc?hP(V;XP(V;XP;iA%u%~m8H$#Aq_|pslQZpfdA7b0gTuYT_gde%VA|({JMlCTw9vTpHa<r;eOMGh40T%FyIMG'
    'wAtA_!`qswu6E}OZ8)H0NSo|w6c-r6jeLdbA}J(=Z2Z;b(@)?me)0gB$`(Du<Wx6=Dsd`Kw=`b%)VT~^$$pMQRQ`i#S1djYO'
    'DGJ$33H7*o|kZ&)>j5a;Cu;FU5g<Xp+Y)rAV7=?f;g;O%@?i7GC!k!?-63zjU@>~Ean&Br(T7oQ!<QUjyXkI<Poigig9xoQN'
    'NHvvRE6?kqKi~Nd&V!l~pUt91+VeMq#|#Xcs+}3$Uhg878^Mty$VKc0Mm3z@K=4fPd^hk+FibE^FibE^FuXGu-qShgiBWdlK'
    'dfd=B$VBVvV3Eyibc;^T$)klz32%9B*Row^c<5m=90l_F0F0hY4(nLykWQFDHwbtd~V+@dn=;HQ9}Uccv|+>L{C_UH#!%+qW'
    '8pjY8>DXk||0fG<!0}C{(1q;pv%8!&}1@M!I=}j4{eDWZfBKhN}rruLMt%<gOkhBqlwK7V?(*TIpArfSg81)=nDDoHm6;es5'
    'V|t`a#7PI0!73OaIT2p5R~3*?V?AqY*m2}7Df13)3Smw-?p2qg$52qg$52qg$52qg%;t8>pBIX7j-rnuObBB$7R?wM4mE_zl'
    'u1pzr_oHDF!7y_SKCBD7XY-J3<dxl`b2QIibL#(I9&LVZXYLlld*(-R8Uu%RmGdwMOOM&#2-y9D{s7xR$y%mAX^ehv|vbQ3T'
    '<ARu1lPi0x0x3DJ(kwd2$7T~xr7$Yw=|*J>DPUId)cR~PwknYMzg-khUtIq!ZT@>r_>;@eNTu576t;k)!>%RMu3dd^NH>qSn'
    'dL(PFc4yR{CLMLu;?;-AFIdL)eZ3HhA+h}pz@w;E&M}BNq32)=+^KL$xB%m9_`S)UHn_GmAR;H%i%wH&Xm5iR&)kAPlD2vFd'
    'X`*JFOr-TnRKpQL>2PdPTw-&PV%2FCg?H^dj^k^dj^k^dj`SCiL3V$=hi`D>XYo>liGtW6+WtlfPvFAeAr`<Fm+!uJYwsjic'
    '0TWOBe^2TZ0^#(v&4^Snfl=Sgw)B@?V)8XOOKUJ%i^f)x|2Wdei?R)buM%HGBDZ@Cney)`Ma22r$-qM~=TvUqHEoaB#^e|_c'
    'Ogq1j)E?NHVT<KjX*5qF8sJYx4<#<o|HyeCf7WTE40ZSD;rBcnbS`zRdMUq?VMFG|m=LqQwf8L+XwUk>N1vZ2%uFGxAr4_20'
    'a=`JkBk#TAUT~Zz_ZtmO-g_s(Od!l8%p}Yt%p}Yt%p}Yt%)INkWb)5D0aQX)e#*>@GNwc*RSs}Hk8h+N5;8HP__x-TV#nYlj'
    'um~h7e@^pW|UEjyK+=3q)H7dDrb~pxObVS*eQE!Mq=SqRGW#Bxah5@oc2oU<|<eAR?H}%tw8;rg^!fI^I|{~ILi`TRC*gV-M'
    'kSkYHMuv)N}(7KJ7<ETfcjF|KaQBu__RALfP=0;h!fpgK&T_hwI((Uza#|{>2L4hjaB>M0l4Hh9&k^%Eet#YHkPCFA0aS*;+'
    ';t<IHxKE&i@uy)iZSq9|Hsyo81v`xbEeEufzgD01nX1UIXuiGIo#VRRik?X;zsl``llb0&SdEPT}GLqGq_To|-D`jx$<C?>C'
    '^S>pamZ$%Uh!Z<4bOccxBiYSiDXfBFn?<#QOE&$|$D1zfLRowz`&a?}q!U?S#qL>a)s-ifj)wbGJL~%UXyyNrKmy~RKd1~?#'
    '9K9y=142JSKSDo3KSDo3KSDo3zdfSgwb$l74d}h_I5dEs>N(@fjJ%6!UjRqEh?S;{HYT0;)-?^MrA?NM)NENYeEB&W%p*n~a'
    '{-+oMa-y6ouFsAHOA_B9lD~oqG?P^i^4V2w6eDfdQPNbbraB=_f|A*<g#4T%HD;7-@pC(lm8b#ef8l7s3w!K4)AOEVQgMuGM'
    'Q;n^kg5r(y}!Te7lfYd$lTN^=dL}UrXGKG_I7{3gF`Y9oP9_)|MLFQl{?wAi{!do3#zHr?Md!Cj|(0Wa{pS3d}Yx1h}sP-06'
    'bx+6oPTOA7A4V}%A>Gc;rScjLUqA~-Lpp!lk!jcJ|-PZs1aa{GLVg<ka>(-OTCz27gr6O9v%6O9v%6OG?AjbD2;@>gY}%vkz'
    '3VTq+Tvb5e<jeW69nX$%C53h{U{}u*aa=TonOd~kPF9k#Z4Pe((B6$P)Y6z86R%j{1J{I?GOxk_2G_DFpsyRy+y%o6~*WX-j'
    '%ie~Gjv0KQhp~B;gq$5$bR9ojFbr!1tP6!<QP%YP3Bx+(F4qoNGwRiw-Wlk=JWtH~Z1hNWveO?%cIv1B+>z%gOFBMg8o${L>'
    'o2GQ%%p!VfoW0q@IKplo<dgjnCA)CY$<kh!d#hGHx<(rT~s?Mm&&G}gmQr>mnfGgmnfGgmne7Vl$+&hK3YzQa&L=rZ!J&3$g'
    '~|1SX4j#1WaqXPHy9tA()^PPUEIP#uO}}CYr^4H9%jmT5Q$@5}5bA2-Y_M<{)Lre|<9h&B?D&kd$H}TxJriR`k|_)ueF-ie&'
    'ah?+KIHH(eRzYpYr!I3Z!h-1XKg)paB6x-0TZ68kBW?vZ8jb;@2{tzLa64gurd9fvq??cF5~Smi|AyF1+fEXAK?I+sGx8an4'
    'a%tQ>^6w)(?Sk<{MZ?DX`r>|(oZ5Nd6aO;||VQlu)@kp{rC!ptw_*y73WUaleB15L@tdY2kxQw`rxQw`rxQw{$I=JlG<L>XN'
    '0+Bss1)|K295`dJl&iSrm0EWrA5)eK{1X~jM{0QKj9QHmLT$n&!OIFR3|cU;LSZO9jOkfw_)2d@ow&v4Cg<u@_Eyx%SYHy-&'
    'eW;wt?LQ?Fy+^PWAiH6DqER*gXv#dxN-Mp+cdWOa(h&-CbRAJ<%rM90hCnecaQ;)kP0Pe%XL?Y-J?yZVYc-_o&hyeBu`6sL7'
    '4I`+f<lP&<iFm&B952dpY7Wj^o04cZnX`YiiQ@+GWUYqlaNmEL4i<#k>i`o5Y*Mo5Y*Mo5Y*Mo5Y(pdTzMU*N>vKPe7Nh<1{'
    'm`X_ooD*PNl9W-R8A7fw03l$c)O4kFo<V{<)zg*lwiPPB3`$Ax6JH)*O|zN|1Gf5F*Wp-YBeEabe<Wzkzrih)`l^F2?JV$6F'
    'hNin?YNHw!5S9)tnF*LXM)MmDpvbQRb_y-V3qCm#xRnz7jq;4PCC(md9>arHqt2e^YV(NB$GpI2k4>#U4?$zw;>*Gp|Gb-xK'
    'nB2QwurbEEb=R{<JJG{f+Tw<D>EyCe^wxb-aE3q#do$J;aMtbUa4y?EWck4FFx`2!R&GmoKC5fvIu54@9|#`^9|#`^AAXq3-'
    '}9fX5I)dZ%V}X@J^g9BHi|z%+jgSrGgY=`Jw5;(&x+QI;0ZNMW{m^S$6&7)!2>1mp){+!Tg_FWfL)fXh3v}TrAZ`F7p#yb1T'
    'Qn|EH{Q7s=dSf%Q*uD(HS=9jH0(97$6Oc7v+Lc_ErvK9cY>IC})SUWp7O|n8d}&&IP0BJ$0!luB_tWK8I#c{X7mv)-!a>OGS'
    '+->}#c>eDp;mnyvNoX4RmY-+NYyVjB`eU&zvz4fo4f`Wkt7Tgq6wnk;?SXX#7kw8pyR({+S|Ai`JWG)AAm!@}F+cuWk9KN|P'
    'b9W<H>E}kOoU3FbLzN~6*WnDT6$PUnasP-;{>=;~8>3t>0HrJ(WBUkCIXO2S2!ByrkHk<2`QXpa=iZqH@*;T?22eXx}5{9_H'
    '2c}<C!Z7>da$U;4_spk!*?S(szHZ4#x~UjJeoh9S3!Ek+=~g2tZd`yiF0^r>jSFpDZg}HDTM^od>|!gjWKW~5$Qx}%j9*G|6'
    'wy{>!&YR^6)Io970HBX%x*xNi;bHL-enazrlUnFL}719e%eulvSc{5ja|s<gL7LaKXU|4)~-3JV_x#$LcwsUQ@Z769&at!Lb'
    'cK<gZOVh-~g>jzV`Zpq8FviiWK|O-i$DAjdWrr(EsxE_>3=fc!KF#i%K4xNsi4ZaQ>p-Jb#$t8ZOz$pMIJS&6PkS|AnDa+a%'
    'Da?5#SyqyDJ*0#f$Ywkie}bSI_@NTs)4mlD4fx#uu8d-9R*EYN7~ov?@aqS3=6f9u~qK7ac4^TS{M_0v250$J1!d_BTL8&el'
    'dRsKR34cZP|+jd~NWMx)ef-(FtV7uJwG!sKDh}zm<@j92N4>)gTe5;$v+H1r3jBr3|;B5JzD$Dkrr}(a~4bJ}}8xDw5b75`p'
    'yC*RIi-+bVf}y5s!@PGn7%E#E%HH~c67JR*iw8=v*)CZL%4<aQr^KuE6%>%aByQJr|J+7_ZMEX_xj5vAByQi#?Lgd4+)mt1+'
    ')mt1+)mv7T5caRI}^8W=5}N7>v@F8tK;@P9FxC2x3A~ZqVx6>aJ%Tqc#x!S=44gLr)8X1IWMDJf^ph5^cEQz)gS;qUS-mdsD'
    '&X)90m}VbU5bDZR#fip;d|pZxdubCAeBcU|jyBC=j^lt;w7eLI!Q0$XwA|Ltq9-PcTQ|qPJrE)CyM!!DqJ5vbSRUlnQ^@B=y'
    'sw+FKP@ge#xJ>o7KZ#1+>Wb~*4qeDlZo!gn0{;S2t>^v@^7_MJpXUYg&FC`##5zXi%n%_V@Z#bIxC0U4=mi5-P6{mZ0i=o6q'
    '0o9Nbo&%mZ-Z6)4u%rw~6r`lUOf4t*e_+}X8RPY<bl?9yDZ7;y&kZ~BL>O$~W(<dB}{&BYSDf{OuarUlD&h&;ZAIZ7NBRr82'
    '5E&5}5g8E~U5<=iot@^c7z&)SLa&)Qh@rMK)Y<{s4Kvh!kKf*!p=xrI0nmEPcYeT^iIb--*;Qp*Tf+zYF(_wS8pV~bZ5A{NC'
    'yH3gfitOc=9K15`!QZ8qn;s2Y1h&-Z^`88E`4FibcWxy2ZOf|1p9GsHAfuIAjQ0zW6@iy=7>KLw?<PvtMpdLOnc3A^P~B)x1'
    'wkG>jb`)nVyxs6+IhGPr06zy;VK)L1Q9jlTXbinZ-96jKu~;R#(Yv7NQlaaCU`$?W=C&OA%~qAlKl%z|L$Y&Vzsrj>2UTs$E'
    'TH;_EOIPm;IeBsI+qcMS0g8*bDn&P7+W*K&&a6yoK-RB>>u=|Yr3yk^G&ZL_bBMpfY%4NXGY6CthhtDD?*EQrgz<I;(>C7_5'
    '6zGF|%Gn$1n#>_T|trNX8g%4x(Z!!ySHVezH;_8IsgyV$cgyV$cgyXk~<DJRO3CB0%_=XeaYs2w7%yZC#<J;w(a6I8S^qh`o'
    '+1#x#rWswOa3o7FGdTN#+xtS*Q=C&n`f6d6Zbw(;_8@^1rIm6`qY@uSPYefJ#_@!8L5qz-Y_w}tPmw5$W%H`1MQ=rmnGxK@^'
    'lq6Jm%TL{M?J%(aE{|eZ$*poJu3xjrp0A%T~N957P!OM>|tuFxUJWqm}QO;LThJjJtYl}FoEkXyd?Qq_Qgd?n*4j;h}OS;{`'
    'v9gGmgVKtJmh}nf)C)1Gq*syij4+lLTkoL1fc-OtPrU5}Xnct5L5O{L!dGDkUh3&AKjwWL(Ms-T=6}2irU*QTV%yRlTXp$8?'
    'r?4$CVKD4OZ=_`Y*pE_>?*RV}U>0gZ>+s!d%^o?!kJDT{opdy-NPOJOxtn6J?SLcJ(e*!aa|s<7;P-zaNwQ<pjS30Xz2E??O'
    'RxE4c}Tx0yGTMmqBoPh5aZh_#I;FjQ);CA0|OSpOqxVn_Nop5zEvn}E3h7;eq(q4P*yt!0HeSC>jz6EZojS=st&k><(xCww{'
    'YP|>w<FjfkiC~81vkWKG2Pz!SF%ZGEL1^WdgjVE4wUqFJYlHA+ln{Z1GK|o;vS&AzTVw1@1S`E25fnn=Wpmstdut*njl})jT'
    'm*~WS_~Ky_(bNoS@xbf1`G!Rs-ilK&9+_3O23YW&4jT&DgC-@!-gUgZ&OC%qJ9t8R7JQq%Ig%x^L{yDylV6n3HEx01KRZInn'
    'ko~+v}yqnI{4<;x?V7FRkgChszE2`cWmM^%WU}CVTy9?De=9@kpLSv#D!Y4z1Me&^3kwvd>=M{3Q9-UOv>T!wnbLH8Ve4ivX'
    's(LcOAr1PKs6uU9KoC`e(n?MW4?92hs;QY<Cb3c|<P#G_E54)~z8^>lEVr`tk0IEFKw1;y}6sFdyYMeW+P8s{gTo(Juhy)|G'
    '{+QeGp6JRTPE5L?(M!|%h0bAMo%3bSB*gPF;3o~IWdxwwe^wG4V2yg1^PyS!LcId+os_wPQjGt$RvDp*epUxxql5zAZ_$(Vd'
    '7vr<z*;<~y;7r!;9zHWt4KDSuSwDQkX9X@Q6cUn_dda2U;cA#NB*$zg9WM2;P~Q5!Gg}FIWN&D8^W3pg;Udp5EfAyRyjEh-T'
    'jM#2FskQ=b!Bgb=aPiac&_ZN$etC}iIB!Pm%XyLB74X-xD2zI?3KN9*_&#kF!<W6IaGT~Y1H-1Cl*(SFncUQH?H@(M;hCe7b'
    '$$|Z4qzdCbXS9$#fwe3e1rAL*Ouk2IAo=<gf6ugyULUuDi0qYwyHuTYFIy2L=9_;CNJsc&wH2HwV$NkZoJL#;U1(dr^bJ#8|'
    'NZOia2(Z$-N}%6eSAa_uU6YsiL+r*U?UY(?*Bk&WR1LoJwx4;8(yJYxgxb6f=*g~IuRUu*XRVwvsl+*a1DIpD`Td&^8olmnh'
    '}z~@|9(l6dOYFw=EZ3UN0r<2(twRk$|v%b4<)7X?CQj}_~K1lT(q`4ww6|KiwOmsSV+0#kzCqto-3N{`1|JV<IR;J{gBz(_I'
    '$D0zqQ=z68o4-w0WIv%fp*f*Bq4|rPBnh?&w%;DMDLL%9V0*Q?(w<>k<M_Zq70Wfo=KaC;X0;}KPWWtlPPWG|Aj5E8w!B9r4'
    '*@_?TD=`lEl6wTPoacQsjXYmDzv96Kl!Bhdgm?Y1uM-_S~VN0v9_HNw9>-J;6-rEwREOnC6Bs}M;Xr(V->v>e9mY$!{@TMBC'
    'TG3t&lTmEqmwEI-%w{EKdz-Q1>x#-hCw;WTa+OTam~R-S$}3^rHNH{8O9Dn_kMbpx?1d8*PW^PHAzOT|D8gU44I%NmII<%4&'
    '?(46>SvKDT|sEU1B4Q#fctR&ky%9xxa{fZ(R1e01i*(LR+Jm1a~XBGwlWYmYNme>zxv%gV+=7YlJt<gsuTj|K1E%T*Ae)NE;'
    'I3WxWz%_3*rR%E>GIjbeuB-kX_9MN$P(e1l~Q)0+lX2`rGR#(nyV#t#)<my4_o*A-r5PBCe>sdmj)Z8@)x{cMbP+PR=h#g2O'
    'w~!*q;F_O|_DhL7q|>;Lq{^1di91HK6B77v*wL3F3FnZ|t44bt3@-{0EP87oh>&Wa0Kua7#2|>gCqt0e1O$uTO(576@YLW#F'
    'i7>Go@r|K<O0FHG`Ce_{xova;`b>9Z=I$;LlEs0{tm(RX6ip>ntpPZy+sQ?Fxh3n4>h6#%PQx+pzH~f@8i(&t^vV<kGl!(I)'
    'cTdbVh9m=BMDVJqLf`2UPf^1r3Jrc5*&$8H+9?ApMzwUa#h2@rQs^Z=K4253ac<!eFYGbyh$J0(1g&0(1g&a<3&gzgajRD`V'
    'jbh0tdm!THYNe69Sz^}=};6Eie#Dz9oL|FKD6z7@>9-mhof$@8e9460TkTf|%h&6t=Kg_|uEvds$?fDdwLX|?v*Gju9sD}d`'
    'pxLZCR@DBAVm~VEWuojoCqL6LbTT6M(6==cdDX)v(-GsZ1^+G1e!;0QlCJz(%dU;5nHZ<Eo6T+983_6VT!Wi3W@~|_*c;*a|'
    'kGCBr56dw!HCs}iNOmIS?L+z6)f<z$CPix?XAIR1z742kMctFWx-0VpPs;k*+A*SwIe?aoW%YiuXVI3iQHnrXW2I$;oO?eHH'
    'i}y#dZdn$G2BSL*Jd&>L@*!(BLpJ^BLv$Sf)P}8hshIEy)jf7hd&hh#A|;+_tr2RAF+;0Y!Xyug*!YZ@g5(~JmI`FvR#~wqu'
    'j+*&bSO19W&Uk*6&!fDhv`7PKpsqTr1co&tjdW_3BA;-)BO$OyC%IYOY2_Z!OI|&Sad2^ECHGZ>=uTaS%`H5*58C#H5Xu;SC'
    'A##)6qj`Z5Q*%EPo<+wXC>o!$1kB{N?2YO)kxUm~VsTEi+~I&V~t1vf#M#jURaUvDaEdTcf|J!D@B)L`90t+|bfm<Hd?{$o1'
    '|NqTumQl|T<l4m=llZX6{!4C{ay4cm(TR91D)u6kY$(sB!PhtM$J${)4)dbZ9)prWjgvo@-`@rO6EFw(404A?S?(Z3s2l?(*'
    'a`Jn;KkyY@c}hq5LsV1}THqV=MFmOKh^T4-d_lRP$ZB#|ZzV(V<w4^N^EK8@%jk|n+?NfEl4><qYt;rp;q+B1BhX%37|Ng4E'
    '<xKukyYeVT#DvJR*T-6kzN_EvU4MS(OUy$97b|dRP#{nJ*kl%U#9i1XDY#!-q#uFvxhe{Tgr^!hQBhT979BrOt2j>c1Ax&8X'
    'N}#))>2lqzf?i8`ljufjcBo`}I{BKw)l%L22PsP(xpPR&figD-6my2W@JXNO&yxb>V_whw?NvYRA=RH~|`;c6*5#pGMablc_'
    'FP#Pq?jh}<o9=58TSwK$mIE5>nLNzoHo8(jwXd5%6z=X<GfKu7GC-)R8tG-#(mI}O@t&`yJP8nn}R%biB<*iAc)>)2_mC1}|'
    '5PGb+Ih&SJ9WD~iuvLI%7YqNicR$61iszy7FjXMq5<sm=j-SL^zq-~jrt>Mv~1{XAA-BMZ0aTzcSf4OPL>wse-I`arnS_-zF'
    'cL%i!#co;F^L5u)CPBNkKtiNfDfv8*u;{Jr9E_DloB7V6=&kG=#+n)V&Y|qB$htNLnQ$)aWp72+@h3Uly3J(0?5*2`{V)hlN'
    '<*{5y9cQSpMkyZ{lKNXdxpTpb9?tBm!2@E46Kv_s$Na3e=V#p8CS)&u2RKA;H-6`i}kYr_OynqR`HOi+eWF5<Z7V#P#mc*(*'
    '>?F!g2BiI!*0jTu21Iw;qwtN_M2?KF{^j+}e%fkK~NII2D=#o?-W^W1i^n{uD?J0jY;^cap`K7SX*dqHC`;+u=4}E9$1vmUg'
    'S#r<S6rMN^BW);Xq@rm00!i>B5&rk0_pMN^BW);Xq@rKv?zi>B5&rq;YZYU7MG9AV{$d8aVE)XR#~^uAGhL|5U$;|cisV0&?'
    'L;?z9ZnJkIUHqimrCpu%W@g(lJH0*qrj2%+oToBTPq#MUKUhUncW`}Qn_w$zzKRtZ>!^aOlhk-C$<5+N*3$pab-#mYq7;uk1'
    'KH;DLwDiv%LwJ%WJT})1)pdpa^{2l*{rS`LJO8QAUyjc@8NX+C@Wu@BmVBo4q8#TooNDsNQET#~MKuFQmZkNW9Dp?biZs6U^'
    'Lu78v(9p3*rD3HZK+t8$zZrl;T7df9&W!ele2&BS&Zrff6W@%n71{JJgv2HK5xe?*F&?%vt(=D7+NmVavAg6UI4xS@b&Z0k5'
    '8X*VD~K~+n1g*W;Ab1s+JcMttfk5QBI2f^&Hdf!Jggr249hL3U2n$Q?s+6NNSSkZWdiJ72W9l^YH$|*U!g6D20(aidI?bQK4'
    'W7WyRp!)c&mh*XBnzh<$4S8ihLrwydp|S&>q6b!#iB<?ht7I!eb<Otn!e9VpWrrQ>HSqjdb}29-W*F#+ME3I%J1CJEnW;gct'
    ')&21+OXJo<NoM{W`;_DgK2)SN$w0|_;EWB}idRi#mMkJ?<Gx2%FX6udnuSt8-)a-PYJ*Fex@$7{c+H-0v$1z^2zH*E^|H{gd'
    'eYRLRG~PA7Bwh9UHe6^O-}4FBhm1zIdZ3u!)DcrwN3=FZLyOo2-ldLp&}t)k{A|fW&RS{X*<mrFHQ<<b`b3<xNh=9{w#es?{'
    '|^uE(d+'
)

def records():
    """Return fresh mutable records in the same structure as extract()."""
    def convert(row):
        index, role, a, b = row
        for side in (a, b):
            for fields in side.values():
                for key, (kind, words) in fields.items(): fields[key] = (kind, tuple(words))
        return (index, role, a, b)
    return [convert(row) for row in json.loads(zlib.decompress(base64.b85decode(_BLOB)))]
