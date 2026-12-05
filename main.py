import socket
import threading
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.clock import Clock
from kivy.core.window import Window

Window.clearcolor = (0.17, 0.18, 0.20, 1)
PORT = 5555


class MobileMessenger(App):
    def build(self):
        self.title = "PyMessenger"
        self.client = None
        self.running = False
        self.nickname = ""

        self.root_layout = BoxLayout(orientation='vertical', padding=12, spacing=10)

        # Панель подключения
        top_bar = BoxLayout(size_hint_y=None, height=48, spacing=8)
        self.ip_input = TextInput(
            hint_text='IP ПК (192.168.1.X)',
            multiline=False,
            font_size='16sp',
            background_color=(0.22, 0.23, 0.25, 1),
            foreground_color=(1, 1, 1, 1),
            hint_text_color=(0.6, 0.6, 0.6, 1)
        )
        self.nick_input = TextInput(
            hint_text='Ваш ник',
            multiline=False,
            font_size='16sp',
            background_color=(0.22, 0.23, 0.25, 1),
            foreground_color=(1, 1, 1, 1),
            hint_text_color=(0.6, 0.6, 0.6, 1)
        )
        self.connect_btn = Button(
            text='Войти',
            size_hint_x=0.45,
            font_size='16sp',
            background_normal='',
            background_color=(0.35, 0.40, 0.95, 1),
            on_press=self.connect_to_server
        )

        top_bar.add_widget(self.ip_input)
        top_bar.add_widget(self.nick_input)
        top_bar.add_widget(self.connect_btn)
        self.root_layout.add_widget(top_bar)

        # Область сообщений
        self.scroll = ScrollView()
        self.chat_label = Label(
            text='Укажите локальный IP компьютера и свой ник, затем нажмите "Войти".\n',
            size_hint_y=None,
            font_size='16sp',
            color=(0.95, 0.95, 0.96, 1),
            halign='left',
            valign='top'
        )
        self.chat_label.bind(
            width=lambda *x: self.chat_label.setter('text_size')(
                self.chat_label, (self.chat_label.width, None)
            )
        )
        self.chat_label.bind(
            texture_size=lambda *x: self.chat_label.setter('height')(
                self.chat_label, self.chat_label.texture_size[1]
            )
        )
        self.scroll.add_widget(self.chat_label)
        self.root_layout.add_widget(self.scroll)

        # Панель отправки
        bottom_bar = BoxLayout(size_hint_y=None, height=52, spacing=8)
        self.msg_input = TextInput(
            hint_text='Написать сообщение...',
            multiline=False,
            font_size='16sp',
            background_color=(0.22, 0.23, 0.25, 1),
            foreground_color=(1, 1, 1, 1),
            hint_text_color=(0.6, 0.6, 0.6, 1)
        )
        self.msg_input.bind(on_text_validate=self.send_message)

        send_btn = Button(
            text='Отправить',
            size_hint_x=0.38,
            font_size='16sp',
            background_normal='',
            background_color=(0.35, 0.40, 0.95, 1),
            on_press=self.send_message
        )

        bottom_bar.add_widget(self.msg_input)
        bottom_bar.add_widget(send_btn)
        self.root_layout.add_widget(bottom_bar)

        return self.root_layout

    def append_text(self, text):
        self.chat_label.text += text + '\n'
        self.scroll.scroll_y = 0

    def connect_to_server(self, instance):
        host = self.ip_input.text.strip()
        self.nickname = self.nick_input.text.strip()
        if not host or not self.nickname:
            self.append_text('[Система]: Введите IP-адрес сервера и ник!')
            return

        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.client.settimeout(5)
        try:
            self.client.connect((host, PORT))
            self.client.settimeout(None)
            self.running = True
            self.connect_btn.disabled = True
            self.ip_input.disabled = True
            self.nick_input.disabled = True
            threading.Thread(target=self.receive, daemon=True).start()
        except Exception as e:
            self.append_text(f'[Ошибка подключения]: {e}')

    def receive(self):
        buffer = ""
        while self.running:
            try:
                chunk = self.client.recv(1024).decode('utf-8')
                if not chunk:
                    break
                buffer += chunk
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    msg = line.strip()
                    if msg == 'NICK':
                        self.client.sendall((self.nickname + "\n").encode('utf-8'))
                    elif msg:
                        Clock.schedule_once(lambda dt, m=msg: self.append_text(m))
            except Exception:
                if self.running:
                    Clock.schedule_once(
                        lambda dt: self.append_text('[Система]: Соединение с сервером разорвано.')
                    )
                break

    def send_message(self, instance):
        text = self.msg_input.text.strip()
        if not text or not self.running:
            return
        self.append_text(f"Вы: {text}")
        self.msg_input.text = ""
        try:
            self.client.sendall((text + "\n").encode('utf-8'))
        except Exception:
            self.append_text('[Система]: Не удалось отправить сообщение.')

    def on_stop(self):
        self.running = False
        if self.client:
            try:
                self.client.sendall("/quit\n".encode('utf-8'))
                self.client.close()
            except Exception:
                pass


if __name__ == '__main__':
    MobileMessenger().run()
