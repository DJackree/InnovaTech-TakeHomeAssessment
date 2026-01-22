import { createAsyncThunk, createSlice, PayloadAction } from "@reduxjs/toolkit";
import { api } from "@/api/axios";
import { deleteConversation } from "@/store/slices/conversationsSlice";

export type Message = {
  id: string;
  conversationId: string;
  agentKey: string;
  role: "user" | "assistant" | "system" | "tool";
  content: string;
  createdAt: string;
  metadata?: Record<string, unknown> | null;
};

export type ConversationWithMessages = {
  conversation: {
    id: string;
    agentKey: string;
    title: string;
    createdAt: string;
    updatedAt: string;
  };
  messages: Message[];
};

type MessagesState = {
  messagesByConversationId: Record<string, Message[]>;
  conversationMetaById: Record<
    string,
    { agentKey: string; title: string; createdAt: string; updatedAt: string }
  >;
  status: "idle" | "loading" | "succeeded" | "failed";
  error?: string;
};

const initialState: MessagesState = {
  messagesByConversationId: {},
  conversationMetaById: {},
  status: "idle",
};

export const fetchConversationMessages = createAsyncThunk(
  "messages/fetchConversationMessages",
  async (conversationId: string) => {
    const res = await api.get<ConversationWithMessages>(
      `/conversations/${conversationId}`
    );
    return res.data;
  }
);

const messagesSlice = createSlice({
  name: "messages",
  initialState,
  reducers: {
    upsertMessage(state, action: PayloadAction<Message>) {
      const msg = action.payload;
      const list = state.messagesByConversationId[msg.conversationId] || [];
      if (list.some((m) => m.id === msg.id)) return;
      state.messagesByConversationId[msg.conversationId] = [...list, msg];
    },
    setMessagesForConversation(
      state,
      action: PayloadAction<{ conversationId: string; messages: Message[] }>
    ) {
      state.messagesByConversationId[action.payload.conversationId] =
        action.payload.messages;
    },
  },
  extraReducers(builder) {
    builder
      .addCase(fetchConversationMessages.pending, (state) => {
        state.status = "loading";
        state.error = undefined;
      })
      .addCase(fetchConversationMessages.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.conversationMetaById[action.payload.conversation.id] = {
          agentKey: action.payload.conversation.agentKey,
          title: action.payload.conversation.title,
          createdAt: action.payload.conversation.createdAt,
          updatedAt: action.payload.conversation.updatedAt,
        };
        state.messagesByConversationId[action.payload.conversation.id] =
          action.payload.messages;
      })
      .addCase(fetchConversationMessages.rejected, (state, action) => {
        state.status = "failed";
        state.error = action.error.message || "Failed to load messages";
      })
      .addCase(deleteConversation.fulfilled, (state, action) => {
        const conversationId = action.payload;
        delete state.messagesByConversationId[conversationId];
        delete state.conversationMetaById[conversationId];
      });
  },
});

export const { upsertMessage, setMessagesForConversation } = messagesSlice.actions;
export default messagesSlice.reducer;

