import { configureStore } from "@reduxjs/toolkit";

import agenciesReducer from "./agenciesSlice";
import incidentsReducer from "./incidentsSlice";


export const store = configureStore({
  reducer: {
    agencies: agenciesReducer,
    incidents: incidentsReducer,
  },
});