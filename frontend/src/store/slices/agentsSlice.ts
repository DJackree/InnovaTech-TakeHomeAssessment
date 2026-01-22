import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import axios from "axios";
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

export type AgentCreate = Omit<Agent, "id">;
export type AgentUpdate = Partial<Omit<Agent, "id" | "key">>;

export type ApiErrorPayload = {
  detail?: unknown;
  message?: string;
  error?: string;
};

function toApiErrorPayload(err: unknown): ApiErrorPayload {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data;
    if (data && typeof data === "object") return data as ApiErrorPayload;
    return { message: err.message };
  }
  return { message: err instanceof Error ? err.message : String(err) };
}

type AgentsState = {
  agents: Agent[];
  status: "idle" | "loading" | "succeeded" | "failed";
  error?: string;
};

const initialState: AgentsState = {
  agents: [],
  status: "idle",
};

export const fetchAgents = createAsyncThunk<
  Agent[],
  void,
  { rejectValue: ApiErrorPayload }
>("agents/fetchAgents", async (_, thunkAPI) => {
  try {
    const res = await api.get<Agent[]>("/agents");
    return res.data;
  } catch (err) {
    return thunkAPI.rejectWithValue(toApiErrorPayload(err));
  }
});

export const createAgent = createAsyncThunk<
  Agent,
  AgentCreate,
  { rejectValue: ApiErrorPayload }
>("agents/createAgent", async (body, thunkAPI) => {
  try {
    const res = await api.post<Agent>("/agents", body);
    return res.data;
  } catch (err) {
    return thunkAPI.rejectWithValue(toApiErrorPayload(err));
  }
});

export const updateAgent = createAsyncThunk<
  Agent,
  { id: string; patch: AgentUpdate },
  { rejectValue: ApiErrorPayload }
>("agents/updateAgent", async (args, thunkAPI) => {
  try {
    const res = await api.put<Agent>(`/agents/${args.id}`, args.patch);
    return res.data;
  } catch (err) {
    return thunkAPI.rejectWithValue(toApiErrorPayload(err));
  }
});

export const deleteAgent = createAsyncThunk<
  string,
  string,
  { rejectValue: ApiErrorPayload }
>("agents/deleteAgent", async (id, thunkAPI) => {
  try {
    await api.delete(`/agents/${id}`);
    return id;
  } catch (err) {
    return thunkAPI.rejectWithValue(toApiErrorPayload(err));
  }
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
        state.error =
          action.payload?.message ||
          action.error.message ||
          "Failed to load agents";
      })
      .addCase(createAgent.fulfilled, (state, action) => {
        state.agents = [...state.agents, action.payload].sort((a, b) =>
          a.key.localeCompare(b.key)
        );
      })
      .addCase(updateAgent.fulfilled, (state, action) => {
        state.agents = state.agents
          .map((a) => (a.id === action.payload.id ? action.payload : a))
          .sort((a, b) => a.key.localeCompare(b.key));
      })
      .addCase(deleteAgent.fulfilled, (state, action) => {
        state.agents = state.agents.filter((a) => a.id !== action.payload);
      });
  },
});

export default agentsSlice.reducer;

