// SPDX-License-Identifier: LGPL-2.1-or-later
// Single-job OCC surface mesher for the Windows LibPack. Keep Netgen's
// process-global meshing state separate from the interactive SMESH plugin.
#include <cmath>
#include <fstream>
#include <iomanip>
#include <limits>
#include <stdexcept>
#include <string>

namespace nglib
{
#include <nglib.h>
#include <nglib_occ.h>
}

using namespace nglib;

static double number(const char* value)
{
    size_t parsed = 0;
    const double n = std::stod(value, &parsed);
    if (value[parsed] || !std::isfinite(n) || n < 0) {
        throw std::invalid_argument("Invalid mesh parameter");
    }
    return n;
}

int main(int argc, char** argv)
{
    if (argc != 9) {
        return 1;
    }
    try {
        Ng_Init();
        Ng_Meshing_Parameters params;
        params.maxh = number(argv[1]);
        params.minh = number(argv[2]);
        params.grading = number(argv[3]);
        params.elementsperedge = number(argv[4]);
        params.elementspercurve = number(argv[5]);
        params.optsurfmeshenable = number(argv[6]) != 0;
        params.quad_dominated = number(argv[7]) != 0;
        const bool secondOrder = number(argv[8]) != 0;
        if (params.maxh <= 0 || params.minh > params.maxh || params.grading <= 0
            || params.grading > 1 || params.elementsperedge <= 0 || params.elementspercurve <= 0) {
            return 2;
        }
        auto* geometry = Ng_OCC_Load_BREP("source.brep");
        if (!geometry) {
            return 3;
        }
        // In the bundled OCC adapter, surface generation takes ownership of
        // the mesh. Releasing it a second time corrupts the heap.
        auto* mesh = Ng_NewMesh();
        if (Ng_OCC_SetLocalMeshSize(geometry, mesh, &params) != NG_OK) {
            return 10;
        }
        if (Ng_OCC_GenerateEdgeMesh(geometry, mesh, &params) != NG_OK) {
            return 11;
        }
        if (Ng_OCC_GenerateSurfaceMesh(geometry, mesh, &params) != NG_OK) {
            return 12;
        }
        if (Ng_GetNSE(mesh) == 0) {
            return 13;
        }

        if (secondOrder) {
            Ng_OCC_Generate_SecondOrder(geometry, mesh);
        }

        std::ofstream out("surface.obj");
        out.exceptions(std::ios::badbit | std::ios::failbit);
        out << std::setprecision(std::numeric_limits<double>::max_digits10);
        for (int n = 1; n <= Ng_GetNP(mesh); ++n) {
            double point[3];
            Ng_GetPoint(mesh, n, point);
            out << "v " << point[0] << ' ' << point[1] << ' ' << point[2] << '\n';
        }
        for (int i = 1; i <= Ng_GetNSE(mesh); ++i) {
            int vertices[NG_SURFACE_ELEMENT_MAXPOINTS];
            auto type = Ng_GetSurfaceElement(mesh, i, vertices);
            auto triangle = [&](int a, int b, int c) {
                out << "f " << vertices[a] << ' ' << vertices[b] << ' ' << vertices[c] << '\n';
            };
            // Mesh::Feature stores linear facets. Keep the second-order
            // boundary nodes when splitting Netgen's curved elements.
            switch (type) {
                case NG_TRIG:
                    triangle(0, 1, 2);
                    break;
                case NG_QUAD:
                    triangle(0, 1, 2);
                    triangle(0, 2, 3);
                    break;
                case NG_TRIG6:
                    triangle(0, 5, 4);
                    triangle(1, 3, 5);
                    triangle(2, 4, 3);
                    triangle(3, 4, 5);
                    break;
                case NG_QUAD8:
                    triangle(0, 4, 7);
                    triangle(1, 5, 4);
                    triangle(2, 6, 5);
                    triangle(3, 7, 6);
                    triangle(4, 5, 6);
                    triangle(4, 6, 7);
                    break;
                default:
                    return 5;
            }
        }
        out.close();
        Ng_OCC_DeleteGeometry(geometry);
        Ng_Exit();
    }
    catch (...) {
        return 6;
    }
    return 0;
}
