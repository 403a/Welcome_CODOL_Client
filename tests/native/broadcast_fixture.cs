// 独立 x86 夹具执行实际消息调用桩，用断言回调验证原版接收函数的参数、就绪条件及单次投递。
using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;

class BroadcastFixture {
    [DllImport("kernel32.dll", SetLastError=true)]
    static extern IntPtr VirtualAlloc(IntPtr address, UIntPtr size, uint allocationType, uint protection);

    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    delegate int Receive(ulong targetId, int targetName, ulong senderId, int senderName,
                         int message, int channel, long timestamp, int formattedTime,
                         int isNew, int speakerType, int isSystem, int isInvestigator);
    [UnmanagedFunctionPointer(CallingConvention.StdCall)]
    delegate int Complete(int success, int error, int speakerType);
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    delegate void Poll();

    const int State = 0x21000000, Ready = 0x0842556f;
    const ulong Sender = 0xf712345689abcdefUL;
    static int confirmations, messages, expectedSpeakerType, expectedChannel;
    static bool expectedSuccess = true;
    static List<Delegate> callbacks = new List<Delegate>();

    static void Map(int address, int size) {
        if (VirtualAlloc(new IntPtr(address), new UIntPtr((uint)size), 0x3000, 0x40).ToInt32() != address)
            throw new Exception("allocation failed at " + address.ToString("x"));
    }
    static void Bytes(int address, byte[] contents) {
        Marshal.Copy(contents, 0, new IntPtr(address), contents.Length);
    }
    static void Write(int address, int value) {
        Marshal.WriteInt32(new IntPtr(address), value);
    }
    static string Text(int address) {
        List<byte> contents = new List<byte>();
        for (int offset = 0; offset < 65536; offset++) {
            byte character = Marshal.ReadByte(new IntPtr(address + offset));
            if (character == 0) return Encoding.UTF8.GetString(contents.ToArray());
            contents.Add(character);
        }
        throw new Exception("unterminated text");
    }
    static void InstallCallback(int address, Delegate callback) {
        callbacks.Add(callback);
        List<byte> instructions = new List<byte>();
        instructions.Add(0xb8); // mov eax, callback; jmp eax，保留调用者的参数栈
        instructions.AddRange(BitConverter.GetBytes(Marshal.GetFunctionPointerForDelegate(callback).ToInt32()));
        instructions.AddRange(new byte[] { 0xff, 0xe0 });
        Bytes(address, instructions.ToArray());
    }
    static int ReceiveMessage(ulong targetId, int targetName, ulong senderId, int senderName,
                              int message, int channel, long timestamp, int formattedTime,
                              int isNew, int speakerType, int isSystem, int isInvestigator) {
        DateTime sentAt = new DateTime(2026, 10, 26, 0, 0, 0, DateTimeKind.Utc);
        long seconds = (long)(sentAt - new DateTime(1970, 1, 1, 0, 0, 0, DateTimeKind.Utc)).TotalSeconds;
        if (targetId != Sender || senderId != Sender || Text(targetName) != "中文玩家"
            || Text(senderName) != "中文玩家" || Text(message) != "一起玩吗？"
            || channel != expectedChannel || timestamp != seconds || Text(formattedTime) != sentAt.ToLocalTime().ToString("HH:mm")
            || isNew != 1 || speakerType != expectedSpeakerType || isSystem != 0 || isInvestigator != 0)
            throw new Exception("wrong native receive arguments");
        if (Marshal.ReadInt32(new IntPtr(State + 4)) != 2)
            throw new Exception("publisher can overwrite live strings during delivery");
        messages++;
        return 1;
    }
    static int CompleteSend(int success, int error, int speakerType) {
        if (success != (expectedSuccess ? 1 : 0) || speakerType != expectedSpeakerType)
            throw new Exception("wrong completion result or speaker type");
        if (expectedSuccess ? error != 0 : error != State + 65536 || Text(error) != "余额或道具不足")
            throw new Exception("wrong completion error");
        confirmations++;
        return 1;
    }
    static Poll LoadPoll(string address) {
        return (Poll)Marshal.GetDelegateForFunctionPointer(new IntPtr(int.Parse(address)), typeof(Poll));
    }
    static int Main(string[] arguments) {
        try {
            expectedSpeakerType = int.Parse(arguments[3]);
            expectedChannel = int.Parse(arguments[4]);
            Map(0x20000000, 65536); Map(State, 65536 + 512); Map(0x28000000, 65536);
            Map(Ready & ~0xffff, 65536);
            InstallCallback(0x2800f090, new Receive(ReceiveMessage));
            InstallCallback(0x28004ab0, new Complete(CompleteSend));
            Bytes(0x20000000, File.ReadAllBytes(arguments[0]));
            Poll pollMessage = LoadPoll(arguments[1]);
            byte[] encodedMessage = File.ReadAllBytes(arguments[2]);
            Bytes(State, encodedMessage);
            pollMessage();
            if (messages != 0 || Marshal.ReadInt32(new IntPtr(State + 4)) != 1)
                throw new Exception("consumed a message before the chat view was ready");
            Marshal.WriteByte(new IntPtr(Ready), 1);
            pollMessage(); pollMessage();
            if (messages != 1 || confirmations != 0)
                throw new Exception("message dispatch is not independent and exact");
            // 本人的编号仅在消费线程从原生身份对象读取。
            Map(0x084a0000, 65536);
            Write(0x084abb14, 0x084a1000);
            Marshal.WriteInt64(new IntPtr(0x084a10f8), unchecked((long)Sender));
            Bytes(State, encodedMessage);
            Marshal.WriteInt64(new IntPtr(State + 20), 0);
            Marshal.WriteInt64(new IntPtr(State + 32), 0);
            pollMessage();
            if (messages != 2 || Marshal.ReadInt32(new IntPtr(State + 4)) != 0)
                throw new Exception("local identity delivery did not release the slot");
            if (expectedSpeakerType != -1) {
                Poll pollCompletion = LoadPoll(arguments[5]);
                Bytes(State, encodedMessage);
                Write(State + 16, 1); Write(State + 12, expectedSpeakerType); Write(State, 1);
                pollCompletion(); pollCompletion();
                if (confirmations != 1 || messages != 2)
                    throw new Exception("send completion consumed a message");
                pollMessage(); pollMessage();
                expectedSuccess = false;
                Bytes(State, encodedMessage);
                Bytes(State + 65536, Encoding.UTF8.GetBytes("余额或道具不足\0"));
                Write(State + 16, 0); Write(State + 12, expectedSpeakerType); Write(State, 1);
                pollMessage(); pollCompletion(); pollCompletion();
                if (confirmations != 2 || messages != 4)
                    throw new Exception("failure and incoming message were not independent");
            }
            GC.KeepAlive(callbacks);
            Console.WriteLine("native receive ABI, readiness and independent send completion passed");
            return 0;
        } catch (Exception error) { Console.WriteLine(error); return 1; }
    }
}
