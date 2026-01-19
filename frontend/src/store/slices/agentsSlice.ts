import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import { api } from "@/api/axios";

export type Agent = {
  id: string;
  key: string;
  name: string;
  description: string;
  color: string;
  systemPrompt: string;
  toolsEnabled: string[];
};

type AgentsState = {
  agents: Agent[];
  status: "idle" | "loading" | "succeeded" | "failed";
  error?: string;
};

const initialState: AgentsState = {
  agents: [],
  status: "idle",
};

export const fetchAgents = createAsyncThunk("agents/fetchAgents", async () => {
  const res = await api.get<Agent[]>("/agents");
  return res.data;
});

const agentsSlice = createSlice({
  name: "agents",
  initialState,
  reducers: {},
  extraReducers(builder) {
    builder
      .addCase(fetchAgents.pending, (state) => {
        state.status = "loading";
        state.error = undefined;
      })
      .addCase(fetchAgents.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.agents = action.payload;
      })
      .addCase(fetchAgents.rejected, (state, action) => {
        state.status = "failed";
        state.error = action.error.message || "Failed to load agents";
      });
  },
});

export default agentsSlice.reducer;

