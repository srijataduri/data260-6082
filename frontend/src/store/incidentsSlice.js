import {
  createAsyncThunk,
  createSlice,
} from "@reduxjs/toolkit";

import {
  createIncident,
  deleteIncident,
  getIncidents,
  updateIncident,
} from "../api";


export const fetchIncidents = createAsyncThunk(
  "incidents/fetchIncidents",
  async (pageSize = 50, thunkApi) => {
    try {
      return await getIncidents(pageSize);
    } catch (error) {
      return thunkApi.rejectWithValue(error.message);
    }
  },
);


export const addIncident = createAsyncThunk(
  "incidents/addIncident",
  async (incident, thunkApi) => {
    try {
      return await createIncident(incident);
    } catch (error) {
      return thunkApi.rejectWithValue(error.message);
    }
  },
);


export const editIncident = createAsyncThunk(
  "incidents/editIncident",
  async ({ incidentId, incident }, thunkApi) => {
    try {
      return await updateIncident(incidentId, incident);
    } catch (error) {
      return thunkApi.rejectWithValue(error.message);
    }
  },
);


export const removeIncident = createAsyncThunk(
  "incidents/removeIncident",
  async (incidentId, thunkApi) => {
    try {
      await deleteIncident(incidentId);
      return incidentId;
    } catch (error) {
      return thunkApi.rejectWithValue(error.message);
    }
  },
);


const incidentsSlice = createSlice({
  name: "incidents",
  initialState: {
    items: [],
    status: "idle",
    error: null,
  },
  reducers: {
    clearIncidentError(state) {
      state.error = null;
    },
      resetIncidents(state) {
      state.items = [];
      state.status = "idle";
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchIncidents.pending, (state) => {
        state.status = "loading";
        state.error = null;
      })
      .addCase(fetchIncidents.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.items = action.payload;
      })
      .addCase(fetchIncidents.rejected, (state, action) => {
        state.status = "failed";
        state.error =
          action.payload || "Unable to load incidents";
      })
      .addCase(addIncident.pending, (state) => {
        state.error = null;
      })
      .addCase(addIncident.fulfilled, (state, action) => {
        state.items.unshift(action.payload);
      })
      .addCase(addIncident.rejected, (state, action) => {
        state.error =
          action.payload || "Unable to create incident";
      })
      .addCase(editIncident.pending, (state) => {
        state.error = null;
      })
      .addCase(editIncident.fulfilled, (state, action) => {
        const index = state.items.findIndex(
          (incident) => incident.id === action.payload.id,
        );

        if (index !== -1) {
          state.items[index] = action.payload;
        }
      })
      .addCase(editIncident.rejected, (state, action) => {
        state.error =
          action.payload || "Unable to update incident";
      })
      .addCase(removeIncident.pending, (state) => {
        state.error = null;
      })
      .addCase(removeIncident.fulfilled, (state, action) => {
        state.items = state.items.filter(
          (incident) => incident.id !== action.payload,
        );
      })
      .addCase(removeIncident.rejected, (state, action) => {
        state.error =
          action.payload || "Unable to delete incident";
      });
  },
});


export const {
  clearIncidentError,
  resetIncidents,
} = incidentsSlice.actions;

export default incidentsSlice.reducer;