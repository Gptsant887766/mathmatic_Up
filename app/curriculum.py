"""Curriculum seed data.

Source of the unit list: UPESSC "Revised Syllabus and Scheme" -> TGT -> Mathematics (Subject Code 07),
effective for exams from 2026, and Advertisement No. 07/2026 (exam scheme). Checked 14 Dec 2026 and
recorded in PROGRESS_TRACKER.md. Unit-wise weightage is NOT officially published.

Topics the student asked for are all present. Topics marked `in_official_syllabus=False` are
foundation topics that are not named in the official text but are needed to learn the named ones.
Re-verify against the next official notification before relying on this as complete.
"""

from __future__ import annotations

SYLLABUS_SOURCE = {
    "authority": "Uttar Pradesh Education Service Selection Commission (UPESSC), Prayagraj",
    "documents": [
        "Revised Syllabus and Scheme -> Trained Graduate Teacher -> Mathematics (Subject Code 07), effective 2026",
        "Advertisement No. 07/2026, Section 9 (exam scheme)",
    ],
    "website": "https://upessc.up.gov.in",
    "verified_on": "2026-12-14",
    "exam_pattern": {
        "total_questions": 120,
        "mathematics_questions": 90,
        "general_knowledge_questions": 30,
        "total_marks": 360,
        "marks_correct": 3,
        "marks_wrong": -1,
        "marks_unattempted": 0,
        "duration_minutes": 120,
        "options_per_question": 4,
        "mode": "Offline OMR",
    },
    "weightage_note": "Unit-wise weightage is not officially published. Any weightage shown elsewhere is unofficial.",
    "caveat": "Re-check the official syllabus when the next UP TGT notification is released.",
}

# (code, name, official units)
MODULES: list[tuple[str, str, str]] = [
    ("M0", "Foundation: Number System, Indices, Surds", "Algebra (part)"),
    ("M1", "School Algebra", "Algebra"),
    ("M2", "Commercial Mathematics", "Commercial Mathematics"),
    ("M3", "Trigonometry and Heights & Distances", "Trigonometry; Complex Numbers (Heights & Distances)"),
    ("M4", "Euclidean Geometry", "Geometry"),
    ("M5", "Coordinate Geometry (2D)", "Coordinate Geometry"),
    ("M6", "Statistics and Probability", "Statistics; Probability"),
    ("M7", "Higher Algebra: Progressions, P&C, Binomial, Series", "Algebra"),
    ("M8", "Matrices and Determinants", "Algebra"),
    ("M9", "Complex Numbers", "Complex Numbers"),
    ("M10", "Calculus I: Limits, Continuity, Differentiation", "Calculus - Differentiation; Real Analysis (part)"),
    ("M11", "Calculus II: Integration and Differential Equations", "Calculus - Integration"),
    ("M12", "Vectors", "Vector Analysis"),
    ("M13", "3D Geometry: Sphere, Cone, Cylinder", "Coordinate Geometry (3D)"),
    ("M14", "Set Theory and Abstract Algebra", "Set Theory"),
    ("M15", "Real Analysis", "Real Analysis"),
    ("M16", "Statics", "Statics"),
    ("M17", "Dynamics", "Dynamics"),
    ("GK", "General Knowledge (30 questions)", "General Knowledge"),
]

# (code, module, name, official unit, subtopics, in_official_syllabus, note)
TOPICS: list[tuple[str, str, str, str, list[str], bool, str]] = [
    # M0
    ("number_system", "M0", "Number System", "Algebra", ["natural, whole, integers, rational, irrational, real", "divisibility rules", "HCF and LCM", "remainders"], True, ""),
    ("indices", "M0", "Indices (Exponents)", "Algebra", ["laws of indices", "zero and negative powers", "fractional powers"], False, "Not named in official text; needed for surds and logarithms."),
    ("surds", "M0", "Surds", "Algebra", ["simplification", "rationalisation", "comparison of surds", "square root of a+sqrt(b)"], True, ""),
    # M1
    ("algebraic_identities", "M1", "Algebraic Identities", "Algebra", ["(a+b)^2, (a-b)^2, a^2-b^2", "(a+b)^3, a^3+b^3", "a^3+b^3+c^3-3abc"], True, "Used throughout polynomials and factorisation."),
    ("polynomials", "M1", "Polynomials, Factorisation and HCF", "Algebra", ["remainder and factor theorem", "factorisation", "HCF and LCM of polynomials"], True, ""),
    ("linear_equations", "M1", "Linear and Simultaneous Equations", "Algebra", ["two variables", "three variables", "consistency"], True, ""),
    ("quadratic_equations", "M1", "Quadratic Equations", "Algebra", ["roots by formula", "discriminant and nature of roots", "sum and product of roots", "forming equations"], True, ""),
    ("logarithms", "M1", "Logarithms", "Algebra", ["definition", "laws of logarithms", "change of base"], True, ""),
    ("ratio_proportion", "M1", "Ratio and Proportion", "Algebra", ["ratio", "proportion", "componendo-dividendo"], True, ""),
    ("sets_basics", "M1", "Sets and Set Operations", "Algebra", ["union, intersection, difference", "Venn diagrams", "n(A u B)"], True, ""),
    # M2
    ("percentage_profit_loss", "M2", "Percentage, Profit and Loss", "Commercial Mathematics", ["percentage change", "profit, loss, discount"], False, "Base skill for commercial maths; official text lists the items below."),
    ("simple_interest", "M2", "Simple Interest", "Commercial Mathematics", ["SI = PRT/100", "amount"], True, ""),
    ("compound_interest", "M2", "Compound Interest", "Commercial Mathematics", ["annual, half-yearly compounding", "CI - SI difference"], True, ""),
    ("time_work", "M2", "Time and Work", "Commercial Mathematics", ["work rates", "pipes and cisterns"], True, ""),
    ("speed_time_distance", "M2", "Speed, Time and Distance", "Commercial Mathematics", ["average speed", "relative speed", "trains, boats"], True, ""),
    ("banking_taxation", "M2", "Banking and Taxation", "Commercial Mathematics", ["recurring deposit", "income tax basics", "GST basics"], True, ""),
    # M3
    ("trig_ratios", "M3", "Trigonometric Ratios and Circular Measure", "Trigonometry", ["radian measure", "ratios of standard angles", "allied angles"], True, ""),
    ("trig_identities", "M3", "Trigonometric Identities and Compound Angles", "Trigonometry", ["sum and difference", "multiple and sub-multiple angles", "identities"], True, ""),
    ("trig_equations", "M3", "Trigonometric Equations", "Trigonometry", ["general solutions"], True, ""),
    ("inverse_trig", "M3", "Inverse Circular Functions", "Trigonometry", ["principal values", "properties"], True, ""),
    ("solution_of_triangles", "M3", "Solution of Triangles", "Trigonometry", ["sine rule, cosine rule", "circumradius, inradius, exradius"], True, ""),
    ("heights_distances", "M3", "Heights and Distances", "Complex Numbers", ["angle of elevation and depression"], True, "Listed under the Complex Numbers heading in the official syllabus."),
    # M4
    ("euclidean_geometry", "M4", "Triangles, Pythagoras, Congruence and Similarity", "Geometry", ["Baudhayana-Pythagoras theorem and extension", "congruence", "similarity"], True, ""),
    ("circle_geometry", "M4", "Circle Theorems", "Geometry", ["chord, arc, sector", "tangent", "alternate segment theorem", "segments of chords"], True, ""),
    # M5
    ("coordinate_basics", "M5", "Cartesian Plane: Distance, Section, Area", "Coordinate Geometry", ["distance formula", "section formula", "area of triangle"], True, ""),
    ("straight_lines", "M5", "Straight Lines and Pair of Lines", "Coordinate Geometry", ["slope and forms of a line", "angle between lines", "pair of straight lines", "angle bisectors"], True, ""),
    ("circles", "M5", "Circles", "Coordinate Geometry", ["standard and general form", "tangent and normal", "chord of contact"], True, ""),
    ("conics", "M5", "Conics: Parabola, Ellipse, Hyperbola", "Coordinate Geometry", ["standard and parametric forms", "general second-degree equation", "transformation of axes", "polar equation of conics"], True, ""),
    # M6
    ("statistics", "M6", "Statistics", "Statistics", ["frequency distribution", "mean, median, mode", "dispersion", "vital statistics", "index numbers"], True, ""),
    ("probability", "M6", "Probability", "Probability", ["classical probability", "addition theorem", "multiplication theorem"], True, "Official text lists only addition and multiplication theorems."),
    # M7
    ("arithmetic_progression", "M7", "Arithmetic Progression (AP)", "Algebra", ["nth term", "sum of n terms", "arithmetic mean"], True, ""),
    ("geometric_progression", "M7", "Geometric Progression (GP)", "Algebra", ["nth term", "sum of n terms", "infinite GP"], True, ""),
    ("harmonic_progression", "M7", "Harmonic Progression (HP) and Means", "Algebra", ["HP", "AM-GM-HM relation"], True, ""),
    ("special_series", "M7", "Special Series and Exponential/Log Series", "Algebra", ["sum of n, n^2, n^3", "exponential series", "logarithmic series"], True, ""),
    ("permutations_combinations", "M7", "Permutations and Combinations", "Algebra", ["nPr, nCr", "arrangements with restrictions"], True, ""),
    ("binomial_theorem", "M7", "Binomial Theorem", "Algebra", ["general term", "middle term", "coefficients"], True, ""),
    ("theory_of_equations", "M7", "Theory of Equations", "Algebra", ["relation between roots and coefficients", "symmetric functions of roots"], True, ""),
    # M8
    ("matrices", "M8", "Matrices", "Algebra", ["types", "addition and multiplication up to 3x3", "transpose, symmetric, skew-symmetric", "inverse"], True, ""),
    ("determinants", "M8", "Determinants", "Algebra", ["up to 3x3", "minors and cofactors", "properties", "Cramer's rule"], True, ""),
    # M9
    ("complex_numbers", "M9", "Complex Numbers", "Complex Numbers", ["algebra of complex numbers", "modulus and argument", "De Moivre's theorem", "functions of a complex variable", "real and imaginary parts"], True, ""),
    # M10
    ("functions", "M10", "Functions and Mappings", "Set Theory", ["domain, range", "composition", "inverse"], True, "Officially under Set Theory (mapping)."),
    ("limits", "M10", "Limits", "Real Analysis", ["standard limits", "L'Hospital idea"], True, ""),
    ("continuity", "M10", "Continuity", "Real Analysis", ["continuity at a point", "types of discontinuity"], True, ""),
    ("differentiation", "M10", "Differentiation", "Calculus - Differentiation", ["standard derivatives", "product, quotient, chain rule", "trig, exponential, log functions"], True, ""),
    ("applications_of_derivatives", "M10", "Applications of Derivatives", "Calculus - Differentiation", ["tangent and normal", "maxima and minima", "Rolle's theorem", "curve tracing"], True, ""),
    # M11
    ("integration", "M11", "Indefinite Integration", "Calculus - Integration", ["standard integrals", "substitution", "by parts", "partial fractions"], True, ""),
    ("definite_integrals", "M11", "Definite Integrals", "Calculus - Integration", ["properties", "evaluation"], True, ""),
    ("area_under_curves", "M11", "Area Bounded by Curves; Volume and Surface", "Calculus - Integration", ["area between curves", "volume and surface of cylinder, cone, sphere"], True, ""),
    ("differential_equations", "M11", "Differential Equations", "Calculus - Integration", ["order and degree", "first order first degree equations"], True, ""),
    # M12
    ("vectors", "M12", "Vectors", "Vector Analysis", ["types of vectors", "dot and cross product", "triple products", "work and moment", "relative velocity"], True, ""),
    # M13
    ("three_d_geometry", "M13", "3D Geometry: Sphere, Cone, Cylinder", "Coordinate Geometry", ["sphere", "cone", "cylinder"], True, "Official 3D content is limited to sphere, cone and cylinder."),
    # M14
    ("relations_mappings", "M14", "Relations, Mappings and Induction", "Set Theory", ["equivalence relation", "composition and inverse mapping", "Peano's postulates", "mathematical induction"], True, ""),
    ("group_theory", "M14", "Group Theory", "Set Theory", ["group", "subgroup", "cyclic group", "order of element", "cosets", "Lagrange's theorem", "homomorphism"], True, ""),
    # M15
    ("real_numbers_sets", "M15", "Real Numbers and Point-set Topology", "Real Analysis", ["axioms of real numbers", "countability", "neighbourhood, open and closed sets", "Bolzano-Weierstrass"], True, ""),
    ("sequences", "M15", "Sequences and Convergence", "Real Analysis", ["limit of sequence", "bounded and monotonic", "Cauchy sequence"], True, ""),
    # M16
    ("statics", "M16", "Statics", "Statics", ["Lami's theorem", "resolution of forces", "equilibrium", "centre of gravity", "common catenary"], True, ""),
    # M17
    ("dynamics", "M17", "Dynamics", "Dynamics", ["projectile", "motion in a plane", "radial and transverse components", "tangential and normal components"], True, ""),
    # GK
    ("gk_current_affairs", "GK", "Current Affairs and Sports", "General Knowledge", ["state, national, international events"], True, ""),
    ("gk_static", "GK", "History, Polity, Economy, Geography", "General Knowledge", ["freedom movement", "Constitution", "economy", "geography"], True, ""),
    ("gk_science_ict", "GK", "General Science and ICT", "General Knowledge", ["health and hygiene", "computer and internet", "educational technology"], True, ""),
]

# The 28 topics the student originally requested, mapped to topic codes.
STUDENT_REQUESTED_TOPICS: dict[str, str] = {
    "Number System": "number_system",
    "Surds": "surds",
    "Indices": "indices",
    "Algebraic Identities": "algebraic_identities",
    "Polynomials": "polynomials",
    "Quadratic Equations": "quadratic_equations",
    "AP": "arithmetic_progression",
    "GP": "geometric_progression",
    "HP": "harmonic_progression",
    "Logarithms": "logarithms",
    "Trigonometry": "trig_ratios",
    "Coordinate Geometry": "coordinate_basics",
    "Straight Lines": "straight_lines",
    "Circles": "circles",
    "Conics": "conics",
    "Limits": "limits",
    "Continuity": "continuity",
    "Differentiation": "differentiation",
    "Applications of Derivatives": "applications_of_derivatives",
    "Integration": "integration",
    "Definite Integrals": "definite_integrals",
    "Area Bounded by Curves": "area_under_curves",
    "Differential Equations": "differential_equations",
    "Matrices": "matrices",
    "Determinants": "determinants",
    "Probability": "probability",
    "Statistics": "statistics",
    "Vectors": "vectors",
    "3D Geometry": "three_d_geometry",
}

# Seed formula bank: topic -> list of (title, formula, Hinglish explanation)
FORMULAS: dict[str, list[tuple[str, str, str]]] = {
    "indices": [
        ("Product law", "a^m * a^n = a^(m+n)", "Same base ho to powers add karo."),
        ("Quotient law", "a^m / a^n = a^(m-n)", "Same base divide ho to powers subtract karo."),
        ("Power of power", "(a^m)^n = a^(mn)", "Power par power ho to multiply karo."),
        ("Zero and negative power", "a^0 = 1 (a != 0),  a^(-n) = 1/a^n", "Negative power ka matlab reciprocal."),
        ("Fractional power", "a^(p/q) = (q-th root of a)^p", "Denominator root batata hai, numerator power."),
    ],
    "surds": [
        ("Product of roots", "sqrt(a) * sqrt(b) = sqrt(ab)", "Sirf a, b >= 0 ke liye."),
        ("Rationalisation", "1/(sqrt(a)+sqrt(b)) = (sqrt(a)-sqrt(b))/(a-b)", "Conjugate se multiply karo, denominator rational ho jata hai."),
    ],
    "number_system": [
        ("HCF x LCM", "HCF(a,b) * LCM(a,b) = a * b", "Sirf do numbers ke liye true hai."),
        ("Divisibility by 9", "Digit sum divisible by 9", "Digits ka sum 9 se divide ho to number bhi 9 se divide hota hai."),
    ],
    "algebraic_identities": [
        ("Square of sum", "(a+b)^2 = a^2 + 2ab + b^2", ""),
        ("Square of difference", "(a-b)^2 = a^2 - 2ab + b^2", ""),
        ("Difference of squares", "a^2 - b^2 = (a+b)(a-b)", ""),
        ("Cube of sum", "(a+b)^3 = a^3 + b^3 + 3ab(a+b)", ""),
        ("Sum of cubes", "a^3 + b^3 = (a+b)(a^2 - ab + b^2)", ""),
        ("Three-cube identity", "a^3+b^3+c^3-3abc = (a+b+c)(a^2+b^2+c^2-ab-bc-ca)", "Agar a+b+c = 0 to a^3+b^3+c^3 = 3abc."),
    ],
    "polynomials": [
        ("Remainder theorem", "p(x) / (x-a) => remainder = p(a)", "Divide kiye bina remainder nikalne ka tareeka."),
        ("Factor theorem", "(x-a) is a factor  <=>  p(a) = 0", ""),
    ],
    "quadratic_equations": [
        ("Quadratic formula", "x = [-b +- sqrt(b^2 - 4ac)] / (2a)", "ax^2 + bx + c = 0 ke roots."),
        ("Discriminant", "D = b^2 - 4ac", "D>0 do alag real roots, D=0 equal roots, D<0 imaginary roots."),
        ("Sum and product of roots", "alpha+beta = -b/a,  alpha*beta = c/a", ""),
    ],
    "logarithms": [
        ("Definition", "log_a(x) = y  <=>  a^y = x", "a > 0, a != 1, x > 0."),
        ("Product rule", "log(mn) = log m + log n", ""),
        ("Quotient rule", "log(m/n) = log m - log n", ""),
        ("Power rule", "log(m^n) = n log m", ""),
        ("Change of base", "log_a(b) = log b / log a", ""),
    ],
    "simple_interest": [
        ("Simple interest", "SI = P * R * T / 100", "P = principal, R = rate % per year, T = years."),
        ("Amount", "A = P + SI", ""),
    ],
    "compound_interest": [
        ("Compound amount", "A = P(1 + R/100)^n", "Yearly compounding."),
        ("Half-yearly", "A = P(1 + R/200)^(2n)", "Rate aadha, time dugna."),
        ("CI - SI for 2 years", "CI - SI = P(R/100)^2", ""),
    ],
    "time_work": [
        ("Combined work", "1/T = 1/A + 1/B", "A aur B saath mein kaam karein to time T."),
    ],
    "speed_time_distance": [
        ("Basic relation", "Distance = Speed x Time", ""),
        ("Average speed (equal distances)", "2xy/(x+y)", "Same distance do alag speeds se."),
        ("km/h to m/s", "multiply by 5/18", ""),
    ],
    "percentage_profit_loss": [
        ("Profit %", "Profit% = (SP - CP)/CP x 100", "Profit hamesha CP par."),
        ("Successive change", "a + b + ab/100", "Do baar percentage change ka net effect."),
    ],
    "trig_ratios": [
        ("Radian-degree", "pi radian = 180 degrees", ""),
        ("Standard values", "sin30=1/2, sin45=1/sqrt2, sin60=sqrt3/2, tan45=1", ""),
        ("Pythagorean identity", "sin^2 x + cos^2 x = 1", ""),
    ],
    "trig_identities": [
        ("sin(A+B)", "sinA cosB + cosA sinB", ""),
        ("cos(A+B)", "cosA cosB - sinA sinB", ""),
        ("Double angle", "sin2A = 2 sinA cosA,  cos2A = cos^2A - sin^2A = 1 - 2sin^2A", ""),
        ("tan(A+B)", "(tanA + tanB)/(1 - tanA tanB)", ""),
    ],
    "solution_of_triangles": [
        ("Sine rule", "a/sinA = b/sinB = c/sinC = 2R", ""),
        ("Cosine rule", "cosA = (b^2 + c^2 - a^2)/(2bc)", ""),
        ("Inradius", "r = Area / s", "s = semi-perimeter."),
    ],
    "heights_distances": [
        ("Height from angle", "h = d * tan(theta)", "d = horizontal distance, theta = angle of elevation."),
    ],
    "coordinate_basics": [
        ("Distance formula", "d = sqrt((x2-x1)^2 + (y2-y1)^2)", ""),
        ("Section formula (internal)", "((m x2 + n x1)/(m+n), (m y2 + n y1)/(m+n))", ""),
        ("Area of triangle", "1/2 |x1(y2-y3) + x2(y3-y1) + x3(y1-y2)|", ""),
    ],
    "straight_lines": [
        ("Slope", "m = (y2 - y1)/(x2 - x1)", ""),
        ("Slope-intercept form", "y = mx + c", ""),
        ("Distance of point from line", "|a x1 + b y1 + c| / sqrt(a^2 + b^2)", ""),
        ("Angle between lines", "tan(theta) = |(m1 - m2)/(1 + m1 m2)|", ""),
    ],
    "circles": [
        ("Standard form", "(x-h)^2 + (y-k)^2 = r^2", "Centre (h,k), radius r."),
        ("General form", "x^2 + y^2 + 2gx + 2fy + c = 0", "Centre (-g,-f), r = sqrt(g^2 + f^2 - c)."),
    ],
    "conics": [
        ("Parabola", "y^2 = 4ax", "Focus (a,0), directrix x = -a, latus rectum 4a."),
        ("Ellipse", "x^2/a^2 + y^2/b^2 = 1, b^2 = a^2(1-e^2)", ""),
        ("Hyperbola", "x^2/a^2 - y^2/b^2 = 1, b^2 = a^2(e^2-1)", ""),
    ],
    "statistics": [
        ("Mean", "x-bar = sum(x)/n", ""),
        ("Empirical relation", "Mode = 3 Median - 2 Mean", "Moderately skewed data ke liye."),
        ("Variance", "sigma^2 = sum(x^2)/n - (x-bar)^2", ""),
    ],
    "probability": [
        ("Classical probability", "P(E) = favourable / total", ""),
        ("Addition theorem", "P(A u B) = P(A) + P(B) - P(A n B)", ""),
        ("Multiplication theorem", "P(A n B) = P(A) P(B|A); independent: P(A)P(B)", ""),
    ],
    "arithmetic_progression": [
        ("nth term", "a_n = a + (n-1)d", ""),
        ("Sum of n terms", "S_n = n/2 [2a + (n-1)d]", ""),
    ],
    "geometric_progression": [
        ("nth term", "a_n = a r^(n-1)", ""),
        ("Sum of n terms", "S_n = a(r^n - 1)/(r - 1), r != 1", ""),
        ("Infinite GP", "S = a/(1 - r), |r| < 1", ""),
    ],
    "harmonic_progression": [
        ("HM of a and b", "H = 2ab/(a+b)", ""),
        ("AM-GM-HM", "AM >= GM >= HM and G^2 = A*H", "Positive numbers ke liye."),
    ],
    "special_series": [
        ("Sum of n", "n(n+1)/2", ""),
        ("Sum of n^2", "n(n+1)(2n+1)/6", ""),
        ("Sum of n^3", "[n(n+1)/2]^2", ""),
        ("Exponential series", "e^x = 1 + x + x^2/2! + x^3/3! + ...", ""),
    ],
    "permutations_combinations": [
        ("Permutations", "nPr = n!/(n-r)!", "Order matter karta hai."),
        ("Combinations", "nCr = n!/(r!(n-r)!)", "Order matter nahi karta."),
    ],
    "binomial_theorem": [
        ("General term", "T(r+1) = nCr x^(n-r) y^r", "(x + y)^n ke liye."),
        ("Sum of coefficients", "sum nCr = 2^n", ""),
    ],
    "theory_of_equations": [
        ("Cubic roots relations", "a+b+c = -q/p, ab+bc+ca = r/p, abc = -s/p", "px^3 + qx^2 + rx + s = 0 ke liye."),
    ],
    "matrices": [
        ("Inverse", "A^(-1) = adj(A)/|A|, |A| != 0", ""),
        ("Transpose of product", "(AB)^T = B^T A^T", ""),
    ],
    "determinants": [
        ("2x2 determinant", "|a b; c d| = ad - bc", ""),
        ("Scalar multiple", "|kA| = k^n |A| for n x n", ""),
        ("Cramer's rule", "x = Dx/D, y = Dy/D, z = Dz/D", ""),
    ],
    "complex_numbers": [
        ("Modulus", "|a + ib| = sqrt(a^2 + b^2)", ""),
        ("Powers of i", "i^2 = -1, i^3 = -i, i^4 = 1", ""),
        ("De Moivre", "(cos t + i sin t)^n = cos nt + i sin nt", ""),
        ("Euler form", "e^(i t) = cos t + i sin t", ""),
    ],
    "limits": [
        ("Standard limit", "lim x->0 sin x / x = 1", "x radian mein."),
        ("Standard limit", "lim x->a (x^n - a^n)/(x - a) = n a^(n-1)", ""),
        ("Standard limit", "lim x->0 (e^x - 1)/x = 1", ""),
    ],
    "differentiation": [
        ("Power rule", "d/dx x^n = n x^(n-1)", ""),
        ("Product rule", "(uv)' = u'v + uv'", ""),
        ("Quotient rule", "(u/v)' = (u'v - uv')/v^2", ""),
        ("Chain rule", "dy/dx = dy/du * du/dx", ""),
        ("Trig derivatives", "(sin x)' = cos x, (cos x)' = -sin x, (tan x)' = sec^2 x", ""),
    ],
    "applications_of_derivatives": [
        ("Tangent slope", "m = dy/dx at (x1, y1)", ""),
        ("Maxima/minima test", "f'(c) = 0; f''(c) < 0 => max, f''(c) > 0 => min", ""),
    ],
    "integration": [
        ("Power rule", "integral x^n dx = x^(n+1)/(n+1) + C, n != -1", ""),
        ("Log rule", "integral 1/x dx = ln|x| + C", ""),
        ("By parts", "integral u dv = uv - integral v du", "ILATE order se u choose karo."),
    ],
    "definite_integrals": [
        ("Newton-Leibniz", "integral_a^b f(x) dx = F(b) - F(a)", ""),
        ("King property", "integral_0^a f(x) dx = integral_0^a f(a - x) dx", ""),
    ],
    "area_under_curves": [
        ("Area under curve", "A = integral_a^b y dx", ""),
        ("Sphere", "V = 4/3 pi r^3, S = 4 pi r^2", ""),
        ("Cone", "V = 1/3 pi r^2 h, CSA = pi r l", ""),
    ],
    "differential_equations": [
        ("Linear DE", "dy/dx + Py = Q => IF = e^(integral P dx)", "y * IF = integral Q * IF dx + C."),
    ],
    "vectors": [
        ("Dot product", "a.b = |a||b| cos(theta)", ""),
        ("Cross product magnitude", "|a x b| = |a||b| sin(theta)", ""),
        ("Scalar triple product", "[a b c] = a.(b x c)", "Parallelepiped ka volume."),
        ("Work done", "W = F.d", ""),
    ],
    "three_d_geometry": [
        ("Sphere", "(x-a)^2 + (y-b)^2 + (z-c)^2 = r^2", ""),
    ],
    "group_theory": [
        ("Lagrange's theorem", "o(H) divides o(G) for subgroup H of finite group G", ""),
    ],
    "statics": [
        ("Lami's theorem", "P/sin(alpha) = Q/sin(beta) = R/sin(gamma)", "Teen forces equilibrium mein; angle opposite force ke beech."),
        ("Resultant of two forces", "R^2 = P^2 + Q^2 + 2PQ cos(theta)", ""),
    ],
    "dynamics": [
        ("Projectile range", "R = u^2 sin(2 theta)/g", ""),
        ("Maximum height", "H = u^2 sin^2(theta)/(2g)", ""),
        ("Time of flight", "T = 2u sin(theta)/g", ""),
    ],
}

COMMON_MISTAKES: dict[str, list[str]] = {
    "indices": ["a^m * a^n ko a^(mn) likh dena", "(a+b)^2 ko a^2 + b^2 maan lena", "negative power ka sign galat karna"],
    "surds": ["sqrt(a+b) = sqrt(a) + sqrt(b) maan lena", "rationalise karte waqt conjugate ka sign galat"],
    "quadratic_equations": ["sum of roots mein minus sign bhool jana (-b/a)", "a = 1 maan lena jab nahi hai"],
    "logarithms": ["log(m+n) = log m + log n likh dena", "base ka dhyan na rakhna"],
    "simple_interest": ["months ko years mein convert na karna"],
    "compound_interest": ["half-yearly mein rate aur time adjust na karna", "amount aur interest mein confusion"],
    "speed_time_distance": ["average speed ko simple average maan lena", "units (km/h vs m/s) mix karna"],
    "percentage_profit_loss": ["profit % ko SP par nikalna", "successive discount ko add kar dena"],
    "trig_ratios": ["degree aur radian mix karna", "quadrant ke hisaab se sign bhool jana"],
    "probability": ["mutually exclusive aur independent events ko same samajhna", "total outcomes galat ginna"],
    "differentiation": ["chain rule mein inner derivative bhool jana", "quotient rule mein numerator ka order ulta"],
    "integration": ["+C bhool jana", "integral of 1/x ko x^0/0 likhna"],
    "arithmetic_progression": ["(n-1)d ki jagah nd lena"],
    "permutations_combinations": ["order matter karta hai ya nahi, ye decide na karna"],
    "determinants": ["3x3 expansion mein sign pattern (+ - +) bhool jana"],
}

LESSON_SEQUENCE: list[tuple[str, str]] = [
    ("Introduction", "Topic kya hai, exam mein kyun important hai, aur pichhle topic se kaise juda hai."),
    ("Basic concept", "Bilkul shuruaat se, roz ki zindagi ki bhasha mein idea samjhao. Ek chhota sawaal poochho aur jawab ka intezaar karo."),
    ("Definitions", "Har term ki saaf definition, English term ke saath Hindi matlab."),
    ("Important formulas", "Saare zaroori formulas list karo (formula_notes se padho)."),
    ("Formula derivation", "Har main formula ko step-by-step derive karo; koi calculation step skip mat karo."),
    ("Solved examples", "Easy se hard tak 3-5 examples, har step likh kar."),
    ("Real-life examples", "1-2 real-life situations jahan ye concept kaam aata hai."),
    ("Shortcut methods", "Exam ke liye shortcuts, pehle normal method ke baad hi."),
    ("Common mistakes", "Students jo galtiyan karte hain, aur unse kaise bachein."),
    ("Easy MCQs", "generate_mcqs(difficulty='easy'). Answer mat batao; student ka attempt lo."),
    ("Moderate MCQs", "generate_mcqs(difficulty='moderate'). Answer attempt ke baad hi."),
    ("Exam-level MCQs", "generate_mcqs(difficulty='exam'). +3/-1 marking yaad dilao."),
    ("Detailed option-wise explanations", "evaluate_test ke result se har option kyun sahi/galat hai, step-by-step."),
    ("Revision notes", "Chhote revision notes banao; naye formulas formula_notes(action='add') se save karo."),
    ("Interactive test", "Chhota final test, evaluate_test se check, phir track_progress se progress save karo."),
]
