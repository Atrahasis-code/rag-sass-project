// Humo del arnés de componentes (US-00-05 · CA-4, CA-5).
//
// Si esto falla no falla la página: falla la capacidad de escribir un test de
// componente que falle, que es de lo que dependen E02 en adelante.

import { describe, expect, test } from "bun:test";
import { render, screen } from "@testing-library/react";
import { useRouter, useSearchParams } from "next/navigation";

import Home from "./page";

describe("arnés de componentes", () => {
  test("renderiza con el DOM registrado", () => {
    render(<Home />);

    expect(screen.getByRole("heading", { name: "Analytics SaaS" })).toBeDefined();
  });

  test("el DOM se limpia entre tests", () => {
    // Si el `cleanup` del preload no corriera, aquí habría dos encabezados y
    // `getByRole` fallaría por ambigüedad en vez de encontrar uno.
    render(<Home />);

    expect(screen.getAllByRole("heading")).toHaveLength(1);
  });

  test("los stubs de next/navigation están activos", () => {
    // Fuera del navegador, `useRouter` de Next lanza «invariant expected app
    // router to be mounted». Es fricción de Next.js, no del runner.
    expect(typeof useRouter().push).toBe("function");
    expect(useSearchParams().get("lo-que-sea")).toBeNull();
  });
});
