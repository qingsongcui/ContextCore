// ESLint 9 flat config. Same rule set as the former .eslintrc:
// eslint:recommended + react/recommended + react/jsx-runtime + react-hooks/recommended,
// with react/prop-types off.
import js from "@eslint/js";
import globals from "globals";
import react from "eslint-plugin-react";
import reactHooks from "eslint-plugin-react-hooks";

export default [
  {
    files: ["**/*.{js,jsx}"],
    ...js.configs.recommended,
  },
  {
    files: ["**/*.{js,jsx}"],
    ...react.configs.flat.recommended,
  },
  {
    files: ["**/*.{js,jsx}"],
    ...react.configs.flat["jsx-runtime"],
  },
  {
    files: ["**/*.{js,jsx}"],
    ...reactHooks.configs["recommended-latest"],
  },
  {
    files: ["**/*.{js,jsx}"],
    languageOptions: {
      ecmaVersion: "latest",
      sourceType: "module",
      globals: {
        ...globals.browser,
        ...globals.es2020,
      },
      parserOptions: {
        ecmaFeatures: { jsx: true },
      },
    },
    settings: {
      react: { version: "19.0" },
    },
    rules: {
      "react/prop-types": "off",
    },
  },
];
