import {
  createAsyncThunk,
  createSlice,
} from "@reduxjs/toolkit";

import {
  createAgency,
  deleteAgency,
  getAgencies,
  updateAgency,
} from "../api";


export const fetchAgencies = createAsyncThunk(
  "agencies/fetchAgencies",
  async (pageSize = 100, thunkApi) => {
    try {
      return await getAgencies(pageSize);
    } catch (error) {
      return thunkApi.rejectWithValue(error.message);
    }
  },
);


export const addAgency = createAsyncThunk(
  "agencies/addAgency",
  async (agency, thunkApi) => {
    try {
      return await createAgency(agency);
    } catch (error) {
      return thunkApi.rejectWithValue(error.message);
    }
  },
);


export const editAgency = createAsyncThunk(
  "agencies/editAgency",
  async ({ agencyId, agency }, thunkApi) => {
    try {
      return await updateAgency(agencyId, agency);
    } catch (error) {
      return thunkApi.rejectWithValue(error.message);
    }
  },
);


export const removeAgency = createAsyncThunk(
  "agencies/removeAgency",
  async (agencyId, thunkApi) => {
    try {
      await deleteAgency(agencyId);
      return agencyId;
    } catch (error) {
      return thunkApi.rejectWithValue(error.message);
    }
  },
);


const agenciesSlice = createSlice({
  name: "agencies",
  initialState: {
    items: [],
    status: "idle",
    error: null,
  },
  reducers: {
    clearAgencyError(state) {
      state.error = null;
    },
    resetAgencies(state) {
      state.items = [];
      state.status = "idle";
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchAgencies.pending, (state) => {
        state.status = "loading";
        state.error = null;
      })
      .addCase(fetchAgencies.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.items = action.payload;
      })
      .addCase(fetchAgencies.rejected, (state, action) => {
        state.status = "failed";
        state.error =
          action.payload || "Unable to load agencies";
      })
      .addCase(addAgency.fulfilled, (state, action) => {
        state.items.push(action.payload);
      })
      .addCase(addAgency.rejected, (state, action) => {
        state.error =
          action.payload || "Unable to create agency";
      })
      .addCase(editAgency.fulfilled, (state, action) => {
        const index = state.items.findIndex(
          (agency) => agency.id === action.payload.id,
        );

        if (index !== -1) {
          state.items[index] = action.payload;
        }
      })
      .addCase(editAgency.rejected, (state, action) => {
        state.error =
          action.payload || "Unable to update agency";
      })
      .addCase(removeAgency.fulfilled, (state, action) => {
        state.items = state.items.filter(
          (agency) => agency.id !== action.payload,
        );
      })
      .addCase(removeAgency.rejected, (state, action) => {
        state.error =
          action.payload || "Unable to delete agency";
      });
  },
});


export const {
  clearAgencyError,
  resetAgencies,
} = agenciesSlice.actions;

export default agenciesSlice.reducer;