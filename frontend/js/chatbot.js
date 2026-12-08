/* ==========================================================================
   POWER HOUSE — BENZ AI Assistant (FastAPI /api/chat Integration)
   ========================================================================== */

(() => {
  'use strict';

  const API = window.PowerHouseAPI;

  const WELCOME_MSG =
    "Hey! I'm BENZ, your personal fitness assistant. Welcome to POWER HOUSE! 💪 How can I help you reach your fitness goals today?";

  function formatTimeNow() {
    return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  }

  class BenzChatbot {
    constructor() {
      this.fab = document.getElementById('benz-fab');
      this.windowEl = document.getElementById('benz-window');
      this.messagesEl = document.getElementById('benz-messages');
      this.formEl = document.getElementById('benz-input-form');
      this.inputEl = document.getElementById('benz-input');
      this.clearBtn = document.getElementById('benz-clear');
      this.minimizeBtn = document.getElementById('benz-minimize');
      this.closeBtn = document.getElementById('benz-close');
      this.modeBadge = document.getElementById('benz-mode-badge');
      this.footerNote = document.getElementById('benz-footer-note');
      this.isBusy = false;
      this.history = [];

      if (!this.windowEl) return;
      this.bindEvents();
      this.resetConversation();
    }

    bindEvents() {
      if (this.fab) {
        this.fab.addEventListener('click', () => {
          const isOpen = this.windowEl.classList.contains('open');
          if (isOpen && !this.windowEl.classList.contains('minimized')) {
            this.close();
          } else {
            this.open();
          }
        });
      }

      this.closeBtn?.addEventListener('click', () => this.close());
      this.minimizeBtn?.addEventListener('click', () => {
        this.windowEl.classList.toggle('minimized');
      });
      this.clearBtn?.addEventListener('click', () => this.resetConversation());

      if (this.formEl) {
        this.formEl.addEventListener('submit', (e) => {
          e.preventDefault();
          const text = this.inputEl.value.trim();
          if (!text || this.isBusy) return;
          this.inputEl.value = '';
          this.sendMessage(text);
        });
      }

      document.querySelectorAll('.benz-chip').forEach((chip) => {
        chip.addEventListener('click', () => {
          const query = chip.dataset.query || chip.textContent.trim();
          if (!this.isBusy) this.sendMessage(query);
        });
      });

      document.querySelectorAll('.open-benz-trigger, [data-open-benz="true"]').forEach((trigger) => {
        trigger.addEventListener('click', (e) => {
          if (trigger.getAttribute('href') === '#benz-ai') {
            setTimeout(() => this.open(), 220);
          } else {
            e.preventDefault();
            this.open();
          }
        });
      });

      document.querySelectorAll('.benz-quick-launch').forEach((btn) => {
        btn.addEventListener('click', () => {
          const prompt = btn.dataset.prompt;
          if (prompt) this.openAndAsk(prompt);
        });
      });
    }

    open() {
      this.windowEl.classList.add('open');
      this.windowEl.classList.remove('minimized');
      this.windowEl.setAttribute('aria-hidden', 'false');
      this.fab?.setAttribute('aria-expanded', 'true');
      setTimeout(() => this.inputEl?.focus(), 140);
    }

    close() {
      this.windowEl.classList.remove('open');
      this.windowEl.setAttribute('aria-hidden', 'true');
      this.fab?.setAttribute('aria-expanded', 'false');
    }

    openAndAsk(promptText) {
      this.open();
      if (!this.isBusy) {
        this.sendMessage(promptText);
      }
    }

    resetConversation() {
      this.history = [];
      if (this.messagesEl) {
        this.messagesEl.innerHTML = '';
        this.appendMessage('bot', WELCOME_MSG);
      }
    }

    appendMessage(sender, text) {
      const wrapper = document.createElement('div');
      wrapper.className = `benz-msg ${sender}`;

      const bubble = document.createElement('div');
      bubble.className = 'benz-bubble';
      bubble.textContent = text;

      const time = document.createElement('span');
      time.className = 'benz-msg-time';
      time.textContent = sender === 'bot' ? `BENZ • ${formatTimeNow()}` : `You • ${formatTimeNow()}`;

      wrapper.appendChild(bubble);
      wrapper.appendChild(time);
      this.messagesEl.appendChild(wrapper);
      this.messagesEl.scrollTop = this.messagesEl.scrollHeight;

      this.history.push({ role: sender === 'bot' ? 'assistant' : 'user', content: text });
    }

    showTyping() {
      const typing = document.createElement('div');
      typing.className = 'benz-typing';
      typing.setAttribute('aria-label', 'BENZ is typing');
      typing.innerHTML = '<span></span><span></span><span></span>';
      this.messagesEl.appendChild(typing);
      this.messagesEl.scrollTop = this.messagesEl.scrollHeight;
      return typing;
    }

    async sendMessage(userText) {
      this.appendMessage('user', userText);
      this.isBusy = true;
      const typingEl = this.showTyping();

      try {
        const res = await API.post('/api/chat', {
          message: userText,
          history: this.history.slice(-8),
        });
        typingEl.remove();

        if (this.modeBadge) {
          this.modeBadge.textContent = res.mode === 'ai' ? 'Live AI' : 'Fallback Mode';
        }
        if (this.footerNote) {
          this.footerNote.textContent =
            res.mode === 'ai'
              ? `Connected to ${res.provider} via FastAPI backend`
              : 'FastAPI Local Fitness FAQ Fallback • Add OPENAI_API_KEY in Backend/.env for LLM mode';
        }

        this.appendMessage('bot', res.reply);
      } catch (err) {
        typingEl.remove();
        this.appendMessage(
          'bot',
          `Connection notice: ${err.message} Please make sure the FastAPI backend is running.`
        );
      } finally {
        this.isBusy = false;
      }
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    window.BenzAssistant = new BenzChatbot();
  });
})();
