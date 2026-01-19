import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import { api } from "@/api/axios";

export type Conversation = {
  id: string;
  agentKey: string;
  title: string;
  createdAt: string;
  updatedAt: string;
};

type ConversationsState = {
  conversations: Conversation[];
  status: "idle" | "loading" | "succeeded" | "failed";
  error?: string;
};

const initialState: ConversationsState = {
  conversations: [],
  status: "idle",
};

export const fetchConversations = createAsyncThunk(
  "conversations/fetchConversations",
  async () => {
    const res = await api.get<Conversation[]>("/conversations");
    return res.data;
  }
);

export const createConversation = createAsyncThunk(
  "conversations/createConversation",
  async (agentKey: string) => {
    const res = await api.post<Conversation>("/conversations", { agentKey });
    return res.data;
  }
);

const conversationsSlice = createSlice({
  name: "conversations",
  initialState,
  reducers: {},
  extraReducers(builder) {
    builder
      .addCase(fetchConversations.pending, (state) => {
        state.status = "loading";
        state.error = undefined;
      })
      .addCase(fetchConversations.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.conversations = action.payload;
      })
      .addCase(fetchConversations.rejected, (state, action) => {
        state.status = "failed";
        state.error = action.error.message || "Failed to load conversations";
      })
      .addCase(createConversation.fulfilled, (state, action) => {
        state.conversations = [action.payload, ...state.conversations];
      });
  },
});

export default conversationsSlice.reducer;

