import { defineConfig } from "orval";

export default defineConfig({
  belen: {
    input: "http://localhost:8000/openapi.json",
    output: {
      target: "./src/api/generated.ts",
      client: "react-query",
      httpClient: "axios",
      baseUrl: "/api/v1",
      override: {
        mutator: {
          path: "./src/api/axios-instance.ts",
          name: "customInstance",
        },
      },
    },
  },
});
