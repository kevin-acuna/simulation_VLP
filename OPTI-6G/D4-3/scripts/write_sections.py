"""Write Sections 5.2 and 5.3 (Kevin) of the OPTI-6G D4.3 deliverable.

Replaces Bastien's highlighted instruction paragraphs by the content below. Maths is written as
placeholders ⟦UnicodeMath⟧ that build_math.ps1 then turns into native Word equations.
Usage: py -3.14 write_sections.py <in.docx> <out.docx>
"""
import copy
import re
import sys
from pathlib import Path

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[2]
ARCH = ROOT / "ArchWG_Presentation" / "figures"
FE = ROOT / "Final_Event" / "figures"

SRC, DST = sys.argv[1], sys.argv[2]
doc = docx.Document(SRC)
PARS = doc.paragraphs


def para_starting(prefix):
    hits = [p for p in PARS if p.text.strip().startswith(prefix)]
    assert len(hits) == 1, (prefix, len(hits))
    return hits[0]


BULLET_PPR = copy.deepcopy(para_starting("Design and theoretical validation for 2D")._p.pPr)
BULLET_PPR.find(qn("w:numPr")).find(qn("w:numId")).set(qn("w:val"), "41")  # bullet list of Section 5.1.1
TABLE_PR = copy.deepcopy(doc.tables[0]._tbl.tblPr)

# Word's BuildUp drops the bold of math alphanumerics: bold vectors go through private-use characters that
# fix_bold.py turns back into bold letters after build_math.ps1.
BOLD = "𝐧𝐭𝐫𝐝𝐚𝐯𝐀𝐖𝐉𝟎𝛉"
TO_PUA = {ord(c): 0xE000 + k for k, c in enumerate(BOLD)}
HATTED = ["𝐧̂", "𝐫̂"]  # bold n and r with a hat accent -> U+E100, U+E101


# Highlighted in yellow as Bastien does: citation keys, figure/table numbers and cross-references inside D4.3
HIGHLIGHT = re.compile(r"(?<=\[)[A-Z]{3}\d{2}[a-z]?(?=\])"
                       r"|(?<=Figure )X\d+|(?<=Table )X\d+"
                       r"|(?<=Section )5(?:\.\d)+|(?<=Sections )5(?:\.\d)+"
                       r"|(?<=\()5\.\d+(?=\))")


def hat_pua(s):
    for k, h in enumerate(HATTED):
        s = s.replace(h, chr(0xE100 + k))
    return s


def math(text):
    return re.sub(r"⟦.+?⟧", lambda m: hat_pua(m.group(0)).translate(TO_PUA), text)


class Writer:
    """Inserts paragraphs, equations, figures and tables after a cursor element."""

    def __init__(self, anchor):
        self.cur = anchor._p

    def _new_p(self):
        p = OxmlElement("w:p")
        self.cur.addnext(p)
        self.cur = p
        return Paragraph(p, PARS[0]._parent)

    @staticmethod
    def _rich(par, text):
        for tok in re.split(r"(\*\*.+?\*\*)", math(text)):
            if tok.startswith("**"):
                par.add_run(tok[2:-2]).bold = True
                continue
            pos = 0
            for m in HIGHLIGHT.finditer(tok):
                if m.start() > pos:
                    par.add_run(tok[pos:m.start()])
                par.add_run(m.group(0)).font.highlight_color = WD_COLOR_INDEX.YELLOW
                pos = m.end()
            if pos < len(tok):
                par.add_run(tok[pos:])

    def p(self, text):
        self._rich(self._new_p(), text)

    def bullets(self, items):
        for it in items:
            par = self._new_p()
            par._p.insert(0, copy.deepcopy(BULLET_PPR))
            self._rich(par, it)

    def eq(self, linear, num):
        par = self._new_p()
        par.add_run(math(f"⟦{linear}#({num})⟧"))

    def figure(self, path, width, number, caption):
        par = self._new_p()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.keep_with_next = True
        par.add_run().add_picture(str(path), width=Inches(width))
        self.caption("Figure", number, caption)

    def caption(self, kind, number, text):
        par = self._new_p()
        par.add_run(f"{kind} ")
        for t in ("X", number):
            par.add_run(t).font.highlight_color = WD_COLOR_INDEX.YELLOW
        self._rich(par, f" – {text}")

    def table(self, rows, widths, number, caption):
        tbl = OxmlElement("w:tbl")
        tbl.append(copy.deepcopy(TABLE_PR))
        tbl.find(qn("w:tblPr")).find(qn("w:tblW")).set(qn("w:w"), str(sum(widths)))
        grid = OxmlElement("w:tblGrid")
        for w in widths:
            gc = OxmlElement("w:gridCol")
            gc.set(qn("w:w"), str(w))
            grid.append(gc)
        tbl.append(grid)
        for r, row in enumerate(rows):
            tr = OxmlElement("w:tr")
            for c, (text, w) in enumerate(zip(row, widths)):
                tc = OxmlElement("w:tc")
                tcpr = OxmlElement("w:tcPr")
                tcw = OxmlElement("w:tcW")
                tcw.set(qn("w:w"), str(w))
                tcw.set(qn("w:type"), "dxa")
                va = OxmlElement("w:vAlign")
                va.set(qn("w:val"), "center")
                tcpr.extend([tcw, va])
                tc.append(tcpr)
                pe = OxmlElement("w:p")
                tc.append(pe)
                par = Paragraph(pe, PARS[0]._parent)
                par.style = doc.styles["BS Table"]
                if r == 0 or c > 0:
                    par.alignment = WD_ALIGN_PARAGRAPH.CENTER if r == 0 or len(widths) > 2 else None
                self._rich(par, f"**{text}**" if r == 0 or c == 0 else text)
                tr.append(tc)
            tbl.append(tr)
        self.cur.addnext(tbl)
        self.cur = tbl
        self.caption("Table", number, caption)


def drop(*prefixes):
    for pre in prefixes:
        p = para_starting(pre)._p
        p.getparent().remove(p)


# Maths helpers (UnicodeMath linear format; U+0305 = bar accent, U+0302 = hat accent, U+2061 = function apply)
BAR, HAT, FA, SP = "\u0305", "\u0302", "\u2061", "\u2003\u2003"  # SP: em spaces between equation parts
Pbar = lambda s: f"P{BAR}_({s})"
nd_hat = f"𝐧{HAT}_d"
cos = f"cos{FA}"

# ----------------------------------------------------------------------------------------------- 5.2.1
w = Writer(para_starting("Already covered in D4.2"))
w.p("The operating principles of the beam steering-based positioning method were introduced in Section 3.1 of "
    "D4.2 [OPT25d], together with the singular value decomposition (SVD) estimator used for the preliminary 2D "
    "tests. They are recalled here in a compact form and updated with two contributions obtained since D4.2: the "
    "3D direction estimators and performance bounds published in [ACU26b], and a broadcast operation, not yet "
    "published, in which a single beam sweep serves any number of UEs without feedback.")
w.p("**System model.** As illustrated in Figure X2, the optical source of the AP is located at the known position "
    "⟦𝐭=[0,0,H]^T⟧ and its optical axis can be steered along K known unit vectors ⟦𝐧_(t,i)⟧, ⟦i=1,…,K⟧, which "
    "form the beam orientation codebook. The UE carries a single PD with unit normal ⟦𝐧_r⟧, located at the unknown "
    "position ⟦𝐫=[x,y,z]^T⟧. We denote by ⟦𝐝=𝐫−𝐭⟧ the AP-to-UE displacement, by ⟦d=‖𝐝‖⟧ the distance and by "
    "⟦𝐧_d=(𝐝)/d⟧ the AP-to-UE direction. For each beam orientation, the UE averages N samples of the received "
    "optical power which, for a Lambertian source in line-of-sight (LoS) conditions, can be modelled as:")
w.eq(f"{Pbar('r,i')}=(C)/(d^2) {cos}^m ϕ_i {cos}ψ+n{BAR}_i,{SP}C=(P_t (m+1) A_\"det\")/2π", "5.1")
w.p(f"where ⟦{cos}ϕ_i=𝐧_(t,i)⋅𝐧_d⟧ and ⟦{cos}ψ=−𝐧_r⋅𝐧_d⟧ are the cosines of the irradiance and incidence angles, "
    f"m is the Lambertian order of the source, related to its half-power semi-angle by "
    f"⟦m=−ln{FA}2∕ln{FA}({cos}Φ_½)⟧, ⟦P_t⟧ is the transmitted optical power, ⟦A_\"det\"⟧ the PD area and "
    f"⟦n{BAR}_i⟧ the residual additive white Gaussian noise (AWGN) after averaging. The constant C only depends on "
    "the hardware and is calibrated once. As in D4.2, positioning is performed in two stages: the direction ⟦𝐧_d⟧ "
    "is first estimated from the K averaged powers, then the distance d is recovered, so that the UE position is "
    "finally given by:")
w.eq(f"𝐫{HAT}=𝐭+d{HAT}  {nd_hat}", "5.2")
w.figure(ARCH / "tcom_geometry.png", 4.6, "2",
         "Geometry and notations of the beam steering-based positioning method with a single steerable AP and a "
         "single-PD UE [ACU26b].")
w.p("**Direction finding.** Since the distance d and the incidence angle ψ are common to all beam orientations, "
    "they cancel out in the power ratios. Taking the first orientation as a reference, each ratio provides a linear "
    "constraint on the direction:")
w.eq(f"β_i=({Pbar('r,i')}/{Pbar('r,1')})^(1/m)=({cos}ϕ_i)/({cos}ϕ_1){SP}⇒{SP}𝐚_i⋅𝐧_d=0", "5.3")
w.p("with ⟦𝐚_i=𝐧_(t,i)−β_i 𝐧_(t,1)⟧, ⟦i=2,…,K⟧. Each ratio thus defines a plane containing ⟦𝐧_d⟧, so that at least K = 3 beam orientations are needed. "
    "Stacking the K − 1 vectors ⟦𝐚_i^T⟧ as the rows of a matrix 𝐀 yields the homogeneous system ⟦𝐀𝐧_d=𝟎⟧, "
    "solved under the constraint ⟦‖𝐧_d‖=1⟧. The SVD estimator of D4.2 takes the right singular vector of 𝐀 "
    "associated with its smallest singular value. The generalised least-squares (GLS) estimator proposed in "
    "[ACU26b] additionally accounts for the noise propagated into the ratios through their covariance matrix "
    "⟦𝐖^(−1)⟧, while remaining in closed form:")
w.eq(f"{nd_hat}=arg{FA}min┬(𝐯∈𝕊^2){FA}〖𝐯^T 𝐀^T 𝐖𝐀𝐯〗", "5.4")
w.p(f"i.e. ⟦{nd_hat}⟧ is the eigenvector of ⟦𝐀^T 𝐖𝐀⟧ associated with its smallest eigenvalue, the weighted "
    "least-squares (WLS) estimator being a simplified version with diagonal weights. Finally, the nonlinear "
    "least-squares (NLS) estimator directly fits the Lambertian model to the normalised powers "
    f"⟦p_i={Pbar('r,i')}∕max┬j{FA}{Pbar('r,j')}⟧, without linearisation:")
w.eq(f"({nd_hat},η{HAT})=arg{FA}min┬(𝐯∈𝕊^2,η>0){FA}∑_(i=1)^K▒(η(𝐧_(t,i)⋅𝐯)^m−p_i)^2", "5.5")
w.p("where η is a free scale factor. This problem is solved iteratively with a Levenberg–Marquardt algorithm and "
    "provides the best accuracy, at a slightly higher computational cost. Since the UE orientation only appears in "
    "the common factor cos ψ, all these estimators are independent of the UE orientation, which makes the method "
    "robust to receiver tilt.")
w.p(f"**Distance recovery.** In cooperative operation, as considered in D4.2 and [ACU26b], the AP is steered towards "
    f"⟦{nd_hat}⟧ and the UE is oriented towards the AP (⟦𝐧_r=−{nd_hat}⟧), so that both cosines are close to 1. "
    f"One additional power measurement ⟦{Pbar('r,K+1')}⟧ then directly gives the distance:")
w.eq(f"d{HAT}=√(C/{Pbar('r,K+1')})", "5.6")
w.p("Cooperative operation maximises the signal-to-noise ratio (SNR) of the ranging measurement, but requires one aligned "
    "measurement, and thus a feedback loop between the UE and the AP, for each UE. Broadcast operation, developed "
    "since D4.2, removes this limitation: the distance is recovered from the same K powers as those used for "
    "direction finding, using the orientation ⟦𝐧_r⟧ of the UE given by its inertial measurement unit (IMU):")
w.eq(f"η{HAT}=(∑_(i=1)^K▒〖{Pbar('r,i')} Q{HAT}_i^m〗)/(∑_(i=1)^K▒Q{HAT}_i^(2m)),{SP}"
     f"d{HAT}=√((C {cos}ψ{HAT})/η{HAT}),{SP}Q{HAT}_i=𝐧_(t,i)⋅{nd_hat},{SP}{cos}ψ{HAT}=−𝐧_r⋅{nd_hat}", "5.7")
w.p(f"where ⟦η{HAT}⟧ is the maximum-likelihood estimate of the amplitude of the Lambertian power profile, which is "
    f"proportional to ⟦{cos}ψ∕d^2⟧. The AP thus periodically repeats the same sweep of K orientations, in a similar "
    "way to the beam sweeping of the synchronisation signal blocks (SSB) in 5G New Radio (NR), and each UE "
    "computes its own position with (5.5), (5.7) and (5.2), without any dedicated measurement or uplink feedback. "
    "The steering time is therefore independent of the number of UEs.")
w.p("**Performance bounds and codebook design.** To quantify the best achievable accuracy, [ACU26b] also derived "
    "the Cramér–Rao lower bounds of the direction and position estimates, referred to as direction error bound "
    "(DEB) and position error bound (PEB), from the Fisher information matrices ⟦𝐉_𝐧⟧ and ⟦𝐉_𝐫⟧ of the K "
    "averaged powers:")
w.eq(f"\"DEB\"=√(\"tr\"(𝐉_𝐧^(−1))),{SP}\"PEB\"=√(\"tr\"(𝐉_𝐫^(−1)))", "5.8")
w.p("These bounds show how the accuracy depends on the SNR and on the number and geometry of the beam "
    "orientations. They were used to optimise the codebook offline with a genetic algorithm (GA) minimising the DEB "
    "over the area to be covered, and as a reference to assess the estimators in Section 5.3.1. The corresponding "
    "bound has also been derived for broadcast operation.")

# ----------------------------------------------------------------------------------------------- 5.2.2
w = Writer(para_starting("Roughly a summary of Section 3.2"))
w.p("All the experimental results of Section 5.3.2, as well as the 2D results reported in D4.2 [OPT25d] and "
    "[ACU26a], were obtained with the same beam steering test bench deployed at UVSQ, whose architecture was "
    "described in Section 3.2 of D4.2. Its 3D configuration is shown in Figure X3 and its main parameters are "
    "summarised in Table X1. It consists of the following components:")
w.bullets([
    "**AP side:** the optical source, here a 940 nm infrared (IR) LED (OSRAM SFH 4725S) driven at 500 mA, is "
    "mounted 2.0 m above the floor on a custom two-axis gimbal made of two Thorlabs motorised rotation stages, which "
    "keep the source at the centre of rotation with an angular resolution of 0.1°. The stages are controlled by the "
    "localisation server (here a computer), which also stores the beam orientation codebook.",
    "**UE side:** a single silicon PIN PD (OSRAM BPX61) followed by a transimpedance amplifier (TIA) is held by a "
    "Universal Robots UR5 robot arm, which sets the position and orientation of the UE and provides the ground "
    "truth.",
    "**Acquisition and processing:** the TIA output is sampled by a data acquisition (DAQ) card at 1 kHz, and the "
    "1,000 samples (1 s) recorded for each beam orientation are averaged into a single RSS value. The direction and "
    "position estimation (GLS, WLS, NLS, distance recovery and ML correction) is then performed on the computer.",
])
w.figure(ARCH / "testbed_3D_photo.png", 2.6, "3",
         "Beam steering test bench used for the experimental validation: steerable IR LED on the two-axis gimbal "
         "(AP) and single-PD receiver held by the robot arm (UE).")
w.p("The 2D tests of D4.2 and [ACU26a] used the same architecture with K = 3 beam orientations over a "
    "0.8 m x 0.8 m area. For the 3D campaign, the measured half-power semi-angle of the LED is 36.7°, i.e. "
    "m = 3.13, and K = 9 beam orientations were recorded at each position (three at 16° and six at 60–64° from "
    "the vertical). The constant C of (5.1) was "
    "calibrated once, with the UE placed below the AP. As planned in Section 3.2.2 of D4.2, the LED and the PD are "
    "intended to be replaced in the final OPTI-6G demonstrator by the OPTI-6G optical antennas, the RSS being read "
    "from the TruPwr™ output of the UE antenna, without any change in the processing.")
w.table([
    ("Element", "Main characteristics"),
    ("AP transmitter", "940 nm IR LED (OSRAM SFH 4725S), 500 mA, 2.0 m above the floor"),
    ("Beam steering", "Two-axis motorised gimbal (2 Thorlabs rotation stages), 0.1° resolution"),
    ("Measured beam", "Half-power semi-angle of 36.7°, Lambertian order m = 3.13"),
    ("Beam codebook", "K = 9 orientations (3 at 16°, 6 at 60–64° from the vertical)"),
    ("UE receiver", "Silicon PIN PD (OSRAM BPX61) with TIA"),
    ("Acquisition", "DAQ at 1 kHz, 1,000 samples (1 s) per beam orientation"),
    ("UE orientations", "Vertical PD and three random tilts of 0–15° at each position"),
    ("Ground truth", "Universal Robots UR5 robot arm"),
    ("Calibration", "Constant C measured once with the UE below the AP"),
], [2400, 6628], "1", "Main parameters of the beam steering test bench used for the 3D experimental validation.")

# ----------------------------------------------------------------------------------------------- 5.3.1.1
w = Writer(para_starting("Basically the TCOM results"))
w.p("The 3D estimators and bounds of Section 5.2.1 were first evaluated by simulation in [ACU26b], in a "
    "3 m x 3 m x 2 m room with the AP at the centre of the ceiling, over 1,792 UE positions and 1,000 noise "
    "realisations per position. The main results are as follows:")
w.bullets([
    "**Codebook design:** optimising the beam orientations with the GA reduces the median DEB by 49 % to 72 % "
    "compared with random orientation sets. With K = 5 optimised orientations, the root mean square (RMS) DEB over "
    "the room is 0.52°. As shown in Figure X4, both bounds decrease with K and with the directivity of the source.",
    "**Accuracy:** with K = 5, the mean 3D positioning error is 1.9–2.3 cm for the GLS, WLS and NLS estimators, the "
    "NLS estimator being the closest to the PEB, and the accuracy further improves with K = 9 (Figure X5). All of "
    "them clearly outperform the SVD estimator with K = 3 orientations.",
    "**Robustness to the UE orientation:** with random receiver tilts, the direction accuracy degrades by less than "
    "3 %, which confirms that the direction estimate does not depend on the UE orientation.",
    "**Computation time:** the processing time per position fix ranges from about 0.02 ms (WLS and GLS) to 0.65 ms (NLS) on a "
    "standard computer, which is negligible compared with the 20 ms extra-latency target.",
])
w.figure(ARCH / "tcom_bounds_vs_K.png", 3.9, "4",
         "RMS direction error bound (DEB) and position error bound (PEB) as a function of the number K of beam "
         "orientations, for several half-power semi-angles of the source [ACU26b].")
w.figure(ARCH / "tcom_cdf_3D_K9.png", 4.3, "5",
         "Empirical CDF of the simulated 3D positioning error obtained with the GLS, WLS and NLS estimators for "
         "K = 5 and K = 9, compared with the PEB and with the SVD estimator with K = 3 [ACU26b].")
w.p("The benefit of exploiting the angular diversity of a single steerable source, rather than the spatial "
    "diversity of several fixed sources, was also assessed in [ACU26a] for 2D positioning. Over a 3 m x 3 m area "
    "with random receiver tilts of up to 20°, the 90th-percentile error obtained in simulation was 3.16 cm with a "
    "single steered LED, against 34.45 cm with conventional RSS-based positioning using four fixed LEDs, whose "
    "RSS-to-distance conversion is strongly biased by the unknown receiver tilt.")

# ----------------------------------------------------------------------------------------------- 5.3.1.2
w = Writer(para_starting("The broadcast results"))
w.p("Broadcast operation (Section 5.2.1) was evaluated by simulation in the same environment. These results have "
    "not been published yet and a dedicated paper is in preparation. Figure X6 illustrates a scenario in which "
    "three UEs with different heights and trajectories, namely a robot vacuum cleaner, a pedestrian with a handheld "
    "device and an automated guided vehicle (AGV), are localised simultaneously from the same periodic sweep of "
    "K = 9 beam orientations, using the NLS estimator (5.5) and the broadcast distance recovery (5.7), with errors of the order of 1 cm "
    "and without any feedback from the UEs to the AP. Over the 1,792 simulated positions, this processing reaches "
    "an RMSE of 2.49 cm with K = 5 and 1.73 cm with K = 9, practically equal to the broadcast PEB (2.49 cm and "
    "1.72 cm, respectively).")
w.figure(ARCH / "bcast_multiuser_3D.png", 4.0, "6",
         "Simulated simultaneous localisation of three UEs (robot vacuum cleaner, pedestrian and AGV) from the same "
         "beam sweeps in broadcast operation (K = 9, NLS estimator).")
w.p("Figure X7 compares the PEB of broadcast and cooperative operation as a function of K. Since the distance is no "
    "longer measured with an aligned beam, the broadcast PEB is 1.3 to 1.5 times higher for K ≥ 5. This moderate "
    "loss is the price paid for removing the aligned measurement and the feedback loop, in exchange for a "
    "localisation service whose steering time and signalling overhead do not depend on the number of UEs. Broadcast "
    "operation however requires the UE orientation, which can be provided by the IMU embedded in most handheld "
    "devices and robots.")
w.figure(ARCH / "bcast_PEB_vs_K.png", 3.5, "7",
         "RMS position error bound of broadcast and cooperative operation as a function of the number K of beam "
         "orientations.")

# ----------------------------------------------------------------------------------------------- 5.3.2.1
w = Writer(para_starting("Roughly a reminder and summary"))
w.p("The experimental validation follows the test procedure proposed in Section 3.3 of D4.2 [OPT25d], itself "
    "derived from the methodology of D2.3 [OPT25c], which has been extended to 3D positioning and to broadcast "
    "operation, so that the second, aligned measurement of D4.2 is no longer needed. Each test is performed as follows:")
w.bullets([
    "**Step 1:** the robot places the UE at a known position ⟦𝐫_p⟧, ⟦p=1,…,N_p⟧, with a known orientation "
    "⟦𝐧_(r,o)⟧, ⟦o=1,…,N_o⟧.",
    "**Step 2:** the AP is steered successively through the K orientations of the codebook. For each orientation, "
    "the UE records L = 1,000 RSS samples and averages them.",
    f"**Step 3:** the UE estimates the direction ⟦{nd_hat}⟧ with the GLS, WLS or NLS estimator, then the distance "
    f"with (5.7) using its known orientation, and finally its position ⟦𝐫{HAT}_(p,o)⟧ with (5.2). The processing "
    "time of this step is measured.",
    f"**Step 4:** the estimate is compared with the ground truth, giving the positioning error "
    f"⟦e_(p,o)=‖𝐫{HAT}_(p,o)−𝐫_p‖⟧ and the direction error, i.e. the angle between ⟦{nd_hat}⟧ and ⟦𝐧_d⟧.",
    "**Step 5:** Steps 2 to 4 are repeated for all UE orientations and then for all UE positions.",
])
w.p("The positioning accuracy is then characterised by the empirical cumulative distribution function (CDF) of all "
    "the errors ⟦e_(p,o)⟧, from which the α-th percentile ⟦ε_(α%)⟧ is extracted, in particular the median "
    "⟦ε_(50%)⟧ and the accuracy KPI ⟦ε_(90%)⟧, as well as by the root mean square error (RMSE):")
w.eq("\"RMSE\"=√(1/(N_p N_o) ∑_(p=1)^(N_p)▒∑_(o=1)^(N_o)▒e_(p,o)^2)", "5.9")
w.p("The extra-latency is evaluated through the processing time of Step 3. As in D4.2, it excludes the time needed "
    "to steer the beam, since the mechanical gimbal used here has not been optimised for speed (see Section 5.4).")
w.p("This procedure was applied in a 3D measurement campaign carried out in 26 sessions between July and November "
    "2026, the robot base being relocated between sessions to cover the whole area. The UE positions cover the "
    "2 m x 2 m target zone centred below the AP at eight heights, between 0.9 m and 1.6 m below the AP, i.e. up to "
    "58° from the AP axis. This represents 774 positions, each measured with a vertical PD and with three random "
    "tilts of 0–15° (⟦N_o=4⟧), i.e. 3,096 position fixes and 37,152 beam power measurements.")

# ----------------------------------------------------------------------------------------------- 5.3.2.2
w = Writer(para_starting("The results from the ongoing measurement campaign"))
w.p("The model-based estimators of Section 5.2.1 were first evaluated without any training, using only the "
    "calibrated constant C. Figure X8 shows the 3D error at each tested position and Figure X9 the CDFs of the "
    "direction and 3D positioning errors over the 2 m x 2 m target zone. The main results are the following:")
w.bullets([
    "**Direction:** the mean direction error is 1.1°, with similar distributions for the vertical and tilted PD, "
    "which experimentally confirms that the direction estimate does not depend on the UE orientation.",
    "**Position:** with the NLS estimator and a vertical PD, the median 3D error is 3.4 cm and ⟦ε_(90%)⟧ is 6.3 cm "
    "(5.8 cm with the GLS estimator), 77 % of the positions being localised with an error below 5 cm. With a tilted "
    "PD, ⟦ε_(90%)⟧ is 6.9 cm. Within the half-power cone of the AP, ⟦ε_(90%)⟧ is 5.3 cm, close to the 5 cm target.",
    "**Spatial distribution:** as shown in Figure X10 and Figure X11, the error is lowest below the AP and "
    "increases towards the corners of the zone. Between 45° and 58° from the AP axis, the median error reaches "
    "4.8 cm and ⟦ε_(90%)⟧ 8.3 cm, with lateral (direction) and radial (distance) components of similar magnitude.",
])
w.figure(FE / "exp3_3D_error_map_zone.png", 3.9, "8",
         "3D positioning error measured at the 774 positions of the 2 m x 2 m target zone (NLS estimator, K = 9, "
         "no training).")
w.figure(FE / "exp3_cdf_direction_position_zone.png", 6.0, "9",
         "Empirical CDF of (a) the direction error and (b) the 3D positioning error over the target zone, for the "
         "NLS and GLS estimators and for vertical and tilted PDs.")
w.figure(FE / "exp3_topview_median_error_zone.png", 3.4, "10",
         "Top view of the median 3D positioning error over all heights in the target zone (NLS estimator).")
w.figure(FE / "exp3_error_vs_offaxis_zone.png", 6.0, "11",
         "Direction error (a) and 3D error with its lateral and radial components (b) as a function of the angle "
         "from the AP axis.")
w.p("These results show that the model-based approach provides centimetre-level 3D accuracy with a single AP and a "
    "single PD, without any training data, but that the accuracy target is only met in the central part of the "
    "zone. The residual error is mainly systematic rather than caused by noise: it results from the mismatch, at "
    "large angles, between the ideal Lambertian model of (5.1) and the real system (radiation pattern of the LED, "
    "angular response of the PD, single calibration constant).")

# ----------------------------------------------------------------------------------------------- 5.3.2.3
w = Writer(para_starting("Basically Slide 12"))
w.p("Since the residual error of the model-based approach is mainly systematic, it can be learnt. We therefore "
    "implemented a hybrid approach, in which ML does not replace the model but corrects its estimate:")
w.eq(f"𝐫{HAT}_\"ML\"=𝐫{HAT}_\"NLS\"+f_𝛉 (𝐫{HAT}_\"NLS\",{Pbar('r,1')},…,{Pbar('r,K')},𝐧_r)", "5.10")
w.p("where ⟦f_𝛉⟧ is a regression model taking as inputs the NLS estimate, the K = 9 averaged powers and the UE "
    "orientation. Two models were compared: an Extra-Trees ensemble of 500 regression trees and a neural network, "
    "namely a multilayer perceptron (MLP) with two hidden layers of 128 and 64 neurons. Both were trained and evaluated on the "
    "target zone only, with a 5-fold cross-validation grouped by position, so that a given position never appears "
    "in both the training and test sets.")
w.figure(FE / "exp3_ml_cdf.png", 3.9, "12",
         "Empirical CDF of the 3D positioning error over the target zone without ML (NLS, model only) and with the "
         "hybrid Extra-Trees and MLP (neural network) corrections, for vertical and tilted PDs.")
w.p("As shown in Figure X12 and Table X2, the ML correction reduces ⟦ε_(90%)⟧ from 6.3 cm to 1.8 cm "
    "(Extra-Trees) and 2.2 cm (MLP) with a vertical PD, and to 2.5 cm and 3.2 cm, respectively, with a "
    "tilted PD, i.e. well below the 5 cm target over the whole 2 m x 2 m zone and the eight tested heights. The additional "
    "processing time is 9.9 ms per fix for the Extra-Trees model and 0.1 ms for the MLP, so that both "
    "remain compatible with the 20 ms extra-latency target, the MLP being the most suitable for "
    "real-time operation. The counterpart of this improvement is a training phase, during which reference "
    "positions must be measured for a given installation.")
w.table([
    ("Metric", "Model only (NLS)", "Hybrid Extra-Trees", "Hybrid MLP"),
    ("Median error, vertical PD", "3.4 cm", "0.8 cm", "1.1 cm"),
    ("⟦ε_(90%)⟧, vertical PD", "6.3 cm", "1.8 cm", "2.2 cm"),
    ("⟦ε_(90%)⟧, tilted PD", "6.9 cm", "2.5 cm", "3.2 cm"),
    ("Processing time per fix", "0.65 ms", "+9.9 ms", "+0.1 ms"),
], [2828, 2000, 2100, 2100], "2",
    "Model-only and ML-corrected 3D positioning performance over the 2 m x 2 m target zone.")


# ----------------------------------------------------------------------------------------------- Table X1 (Bastien)
KPI_FIXES = [  # replaced inside the runs, so that Bastien's formatting is kept
    ("of 1.9 cm (Extra-Trees) and 2.6 cm (MLP)", "of 1.8 cm (Extra-Trees) and 2.2 cm (MLP)"),
    ("2.5 cm and 3.5 cm, respectively", "2.5 cm and 3.2 cm, respectively"),
    ("of 5.5 cm with a vertical PD", "of 6.3 cm with a vertical PD"),
    ("median error of 2.9 cm", "median error of 3.4 cm"),
    ("decreasing to 4.8 cm within", "decreasing to 5.3 cm within"),
    (" for the MLP or 8.5 ", " for the MLP or 9.9 "),
]
kpi_table = next(t for t in doc.tables if t.rows[0].cells[0].text.strip() == "KPI and target")
runs = [r for row in kpi_table.rows for c in row.cells for p in c.paragraphs for r in p.runs]
for old, new in KPI_FIXES:
    hits = [r for r in runs if old in r.text]
    assert len(hits) == 1, (old, len(hits))
    hits[0].text = hits[0].text.replace(old, new)

# User's hand edit of 2026-12-02 11:31 (backup _user-edit_2026-12-02_1131): highlight removed from two notes of 5.1.2
for start in ("The corresponding theoretical developments", "in which the distance is estimated directly"):
    hits = [r for p in PARS for r in p.runs if r.text.startswith(start) and r.font.highlight_color]
    assert len(hits) == 1, (start, len(hits))
    hits[0].font.highlight_color = None

# Bastien's figure / table placeholders renumbered in document order (his Table X1 and Figure X2 come after ours)
for prefix, old, new in [("The results presented in the previous sections", "X1", "X3"), ("Table X1", "X1", "X3"),
                         ("When integrated within the OPTI-6G", "X2", "X13"), ("Figure X2", "X2", "X13")]:
    hits = [r for r in para_starting(prefix).runs if r.text == old]
    assert len(hits) == 1, (prefix, len(hits))
    hits[0].text = new

drop("Already covered in D4.2", "Roughly a summary of Section 3.2", "Basically the TCOM results",
     "The ICC 2026 2D results may", "The broadcast results", "Roughly a reminder and summary",
     "The results from the ongoing measurement campaign", "About the 2D experimental results",
     "Basically Slide 12")
doc.save(DST)
print("saved", DST)
